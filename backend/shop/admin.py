from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone

from .audit import log_action
from .models import Address, AuditLog, Category, Customer, DeliveryEvent, Employee, Order, OrderItem, Payment, Product, ProductLanguage, PromoCode, Review, StockLog, StockRequest, StoreReview, SupportTicket, TicketMessage, WishlistItem
from .permissions import RoleAdminMixin, get_role
from .services import ShopError, notify_waiting_customers, refund_payment
from .tickets import add_support_message


class ProductLanguageInline(RoleAdminMixin, admin.TabularInline):
    """Языки книги: одна строка таблицы product_languages = один язык."""

    model = ProductLanguage
    extra = 1
    edit_roles = ["warehouse"]
    view_roles = ["finance", "manager"]


@admin.register(Product)
class ProductAdmin(RoleAdminMixin, admin.ModelAdmin):
    edit_roles = ["warehouse"]
    view_roles = ["finance", "manager"]
    inlines = [ProductLanguageInline]
    list_display = ["product_id", "product_name", "author", "category", "price", "stock_quantity"]
    list_editable = ["stock_quantity"]

    def save_model(self, request, obj, form, change):
        # Каждое изменение склада сотрудником пишется в STOCK_LOG с его личным логином.
        # Склад и лог сохраняются в одной транзакции: либо оба, либо ни одного.
        old_stock = None
        if change and "stock_quantity" in form.changed_data:
            old_stock = Product.objects.get(pk=obj.pk).stock_quantity
        with transaction.atomic():
            super().save_model(request, obj, form, change)
            if old_stock is not None and obj.stock_quantity != old_stock:
                diff = obj.stock_quantity - old_stock
                StockLog.objects.create(
                    product=obj,
                    employee=Employee.objects.filter(user=request.user).first(),
                    change_amount=diff,
                    reason="delivery" if diff > 0 else "correction",
                )
        # Книга вернулась на склад — уведомляем тех, кто её ждал (FR-07, критерий 4)
        if obj.stock_quantity > 0:
            notify_waiting_customers(obj.pk)


@admin.register(Customer)
class CustomerAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["finance", "manager", "support"]
    list_display = ["customer_id", "full_name", "email", "phone", "registered_at"]


@admin.register(Category)
class CategoryAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["warehouse", "finance", "manager", "support"]
    edit_roles = ["warehouse", "manager"]
    list_display = ["category_id", "category_name"]


@admin.register(Address)
class AddressAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["support", "finance", "manager"]
    edit_roles = ["support", "manager"]
    list_display = [
        "address_id", "customer", "city", "full_address", "within_city",
        "entrance", "apartment", "intercom_code", "floor", "is_default",
    ]
    list_filter = ["city", "within_city", "is_default"]
    search_fields = ["customer__full_name", "customer__email", "city", "full_address"]
    fields = [
        "customer", "city", "full_address", "within_city", "entrance",
        "apartment", "intercom_code", "floor", "is_default",
    ]


class OrderItemInline(RoleAdminMixin, admin.TabularInline):
    model = OrderItem
    extra = 0
    # склад здесь больше не видит заказы, поэтому его нет в списке
    view_roles = ["finance", "manager", "support"]


class PaymentInline(RoleAdminMixin, admin.TabularInline):
    model = Payment
    extra = 0
    view_roles = ["finance", "manager"]


class DeliveryEventInline(RoleAdminMixin, admin.TabularInline):
    """История доставки. Только чтение: статус меняется на странице сотрудника на сайте."""

    model = DeliveryEvent
    extra = 0
    view_roles = ["finance", "manager", "support"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PromoCode)
class PromoCodeAdmin(RoleAdminMixin, admin.ModelAdmin):
    edit_roles = ["manager"]
    view_roles = ["finance", "support"]
    list_display = ["code", "discount_percent", "min_order_total", "valid_until", "max_uses", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["code"]


@admin.register(Order)
class OrderAdmin(RoleAdminMixin, admin.ModelAdmin):
    edit_roles = ["finance", "support"]
    # склад убран: в заказах видны имя, email и адрес покупателя (чувствительные данные)
    view_roles = ["manager"]
    list_display = ["order_id", "customer", "address", "status", "delivery_status", "order_date", "reserved_until"]
    list_filter = ["status", "delivery_status"]
    # Доставка идёт по шагам с историей, скидку считает сайт: руками эти поля не меняются
    readonly_fields = ["delivery_status", "promo_code", "discount_amount"]
    inlines = [OrderItemInline, PaymentInline, DeliveryEventInline]


@admin.register(Payment)
class PaymentAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["finance", "manager"]
    list_display = ["payment_id", "order", "transaction_id", "amount", "status",
                    "refund_reason", "refunded_at", "paid_at"]
    list_filter = ["status"]
    actions = ["refund_changed_mind", "refund_defective", "refund_other"]

    def has_refund_permission(self, request):
        # возврат могут делать только finance и admin
        return get_role(request.user) in ["finance", "admin"]

    def _refund(self, request, queryset, reason):
        employee = Employee.objects.filter(user=request.user).first()
        done = 0
        for payment in queryset:
            try:
                refund_payment(payment.pk, employee=employee, reason=reason)
                log_action(request.user, AuditLog.Action.PAYMENT_REFUND, "payment", payment.pk,
                           f"order {payment.order_id}, reason: {reason}")
                done += 1
            except ShopError as error:
                self.message_user(request, f"Payment {payment.pk}: {error.message}",
                                  level=messages.ERROR)
        if done:
            self.message_user(request, f"Refunded payments: {done}", level=messages.SUCCESS)

    @admin.action(description="Refund selected: customer changed mind", permissions=["refund"])
    def refund_changed_mind(self, request, queryset):
        self._refund(request, queryset, "changed_mind")

    @admin.action(description="Refund selected: defective item", permissions=["refund"])
    def refund_defective(self, request, queryset):
        self._refund(request, queryset, "defective")

    @admin.action(description="Refund selected: other reason", permissions=["refund"])
    def refund_other(self, request, queryset):
        self._refund(request, queryset, "other")
    
    def has_delete_permission(self, request, obj=None):
        # платежи не удаляются никем (даже admin): история денег должна сохраняться, для отмены есть возврат
        return False


@admin.register(StockLog)
class StockLogAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["warehouse", "manager"]
    list_display = ["log_id", "product", "employee", "change_amount", "reason", "changed_at"]


@admin.register(StockRequest)
class StockRequestAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["warehouse", "support", "manager"]
    edit_roles = ["warehouse", "support", "manager"]
    list_display = ["request_id", "customer", "product", "requested_at", "notified", "notified_at"]
    list_filter = ["notified"]


@admin.register(WishlistItem)
class WishlistItemAdmin(RoleAdminMixin, admin.ModelAdmin):
    # Избранное — данные покупателя: сотрудники только смотрят (менеджер видит, что люди хотят купить)
    view_roles = ["manager", "support"]
    list_display = ["wishlist_item_id", "customer", "product", "added_at"]
    search_fields = ["customer__email", "product__product_name"]


@admin.register(Review)
class ReviewAdmin(RoleAdminMixin, admin.ModelAdmin):
    # Поддержка и менеджер видят отзывы и могут удалить грубый или спам
    view_roles = ["support", "manager"]
    edit_roles = ["support", "manager"]
    list_display = ["review_id", "product", "customer", "rating", "created_at"]
    list_filter = ["rating"]
    search_fields = ["product__product_name", "customer__email", "comment"]


@admin.register(StoreReview)
class StoreReviewAdmin(RoleAdminMixin, admin.ModelAdmin):
    view_roles = ["support", "manager"]
    edit_roles = ["support", "manager"]
    list_display = ["review_id", "customer", "rating", "created_at"]
    list_filter = ["rating"]
    search_fields = ["customer__full_name", "customer__email", "comment"]

class TicketMessageInline(RoleAdminMixin, admin.TabularInline):
    """Переписка внутри обращения. Старые сообщения только читаются, поддержка добавляет новые."""

    model = TicketMessage
    extra = 1
    fields = ["author", "employee", "created_at", "text"]
    readonly_fields = ["author", "employee", "created_at"]
    edit_roles = ["support"]
    view_roles = ["finance", "manager"]

    def has_change_permission(self, request, obj=None):
        return False  # написанное сообщение не редактируется

    def has_delete_permission(self, request, obj=None):
        return False  # и не удаляется: переписка это история


class AwaitingReplyFilter(admin.SimpleListFilter):
    """Ждёт ли обращение ответа поддержки: последнее сообщение от покупателя и обращение не закрыто."""

    title = "reply"
    parameter_name = "reply"

    def lookups(self, request, model_admin):
        return [("awaiting", "Awaiting reply"), ("answered", "Answered")]

    def queryset(self, request, queryset):
        if self.value() == "awaiting":
            return queryset.exclude(status=SupportTicket.Status.CLOSED).exclude(last_author="support")
        if self.value() == "answered":
            return queryset.filter(last_author="support")
        return queryset


class OverdueFilter(admin.SimpleListFilter):
    """Просроченные: срок ответа прошёл, а обращение не закрыто и без ответа."""

    title = "deadline"
    parameter_name = "deadline"

    def lookups(self, request, model_admin):
        return [("overdue", "Overdue")]

    def queryset(self, request, queryset):
        if self.value() == "overdue":
            return queryset.exclude(status=SupportTicket.Status.CLOSED).filter(due_at__lt=timezone.now())
        return queryset


@admin.register(SupportTicket)
class SupportTicketAdmin(RoleAdminMixin, admin.ModelAdmin):
    # support обрабатывает обращения; manager и finance только читают; склад не видит
    edit_roles = ["support"]
    view_roles = ["finance", "manager"]
    list_display = ["ticket_id", "order", "customer", "topic", "status", "message_preview",
                    "created_at", "due_at", "overdue", "replied_at", "handled_by"]
    list_filter = ["status", "topic", AwaitingReplyFilter, OverdueFilter]
    # Текст покупателя менять нельзя. Поддержка отвечает в блоке «Ticket messages» внизу страницы,
    # а статус меняет в поле выше. Срок ответа ставится автоматически.
    readonly_fields = ["order", "customer", "topic", "message", "created_at", "handled_by",
                       "closed_at", "replied_at", "due_at", "staff_reply"]
    fields = ["order", "customer", "topic", "message", "status", "created_at", "due_at", "handled_by",
              "closed_at", "replied_at"]
    inlines = [TicketMessageInline]
    actions = ["take_in_work", "close_selected"]

    def get_queryset(self, request):
        last_message = TicketMessage.objects.filter(ticket=OuterRef("pk")).order_by("-created_at", "-message_id")
        # last_author: кто написал последним (customer или support); нужен фильтру «Awaiting reply»
        queryset = super().get_queryset(request).annotate(last_author=Subquery(last_message.values("author")[:1]))
        if get_role(request.user) == "finance":
            # финансист видит только обращения по возврату
            queryset = queryset.filter(topic=SupportTicket.Topic.REFUND)
        return queryset

    @admin.display(description="Message")
    def message_preview(self, obj):
        text = " ".join(obj.message.split())
        return text if len(text) <= 60 else text[:60] + "…"

    @admin.display(boolean=True, description="Overdue")
    def overdue(self, obj):
        return bool(obj.due_at and obj.due_at < timezone.now() and obj.status != SupportTicket.Status.CLOSED)

    def has_add_permission(self, request, obj=None):
        return False  # обращения создаёт только покупатель через сайт

    def has_delete_permission(self, request, obj=None):
        return False  # история обращений не удаляется

    def has_handle_permission(self, request):
        return get_role(request.user) in ["support", "admin"]

    def save_model(self, request, obj, form, change):
        old_status = form.initial.get("status")
        if "status" in form.changed_data:
            if obj.handled_by is None:
                obj.handled_by = Employee.objects.filter(user=request.user).first()
            obj.closed_at = timezone.now() if obj.status == SupportTicket.Status.CLOSED else None
        super().save_model(request, obj, form, change)
        if "status" in form.changed_data:
            closed = obj.status == SupportTicket.Status.CLOSED
            log_action(
                request.user,
                AuditLog.Action.TICKET_CLOSED if closed else AuditLog.Action.TICKET_STATUS,
                "support_ticket", obj.pk, f"{old_status} -> {obj.status}",
            )

    def save_formset(self, request, form, formset, change):
        if formset.model is not TicketMessage:
            return super().save_formset(request, form, formset, change)
        employee = Employee.objects.filter(user=request.user).first()
        for message in formset.save(commit=False):
            if message.pk or not message.text.strip():
                continue  # старые сообщения не меняются, пустые не сохраняются
            add_support_message(form.instance, message.text.strip(), employee, message=message)
            log_action(request.user, AuditLog.Action.TICKET_REPLY, "support_ticket", form.instance.pk,
                       f"message {message.pk}")

    @admin.action(description="Take selected tickets into work", permissions=["handle"])
    def take_in_work(self, request, queryset):
        employee = Employee.objects.filter(user=request.user).first()
        done = 0
        for ticket in queryset.filter(status=SupportTicket.Status.OPEN):
            ticket.status = SupportTicket.Status.IN_PROGRESS
            ticket.handled_by = employee
            ticket.save(update_fields=["status", "handled_by"])
            log_action(request.user, AuditLog.Action.TICKET_TAKEN, "support_ticket", ticket.pk, "open -> in_progress")
            done += 1
        self.message_user(request, f"Tickets taken into work: {done}", level=messages.SUCCESS)

    @admin.action(description="Close selected tickets", permissions=["handle"])
    def close_selected(self, request, queryset):
        employee = Employee.objects.filter(user=request.user).first()
        done = 0
        for ticket in queryset.exclude(status=SupportTicket.Status.CLOSED):
            old_status = ticket.status
            ticket.status = SupportTicket.Status.CLOSED
            ticket.closed_at = timezone.now()
            if ticket.handled_by is None:
                ticket.handled_by = employee
            ticket.save(update_fields=["status", "closed_at", "handled_by"])
            log_action(request.user, AuditLog.Action.TICKET_CLOSED, "support_ticket", ticket.pk, f"{old_status} -> closed")
            done += 1
        self.message_user(request, f"Tickets closed: {done}", level=messages.SUCCESS)


@admin.register(AuditLog)
class AuditLogAdmin(RoleAdminMixin, admin.ModelAdmin):
    """Журнал действий сотрудников. Смотреть могут admin и manager; менять и удалять не может никто."""

    view_roles = ["manager"]
    edit_roles = []
    list_display = ["created_at", "actor", "action", "object_type", "object_id", "details"]
    list_filter = ["action", "object_type"]
    search_fields = ["actor", "object_id", "details"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Employee)
class EmployeeAdmin(RoleAdminMixin, admin.ModelAdmin):
    # логин и имя берём у связанного пользователя Django: своей копии в Employee больше нет
    list_display = ["employee_id", "login", "full_name", "role", "is_active"]
    readonly_fields = ["is_active"]

    @admin.display(description="Login", ordering="user__username")
    def login(self, employee):
        return employee.user.get_username()

    @admin.display(description="Full name")
    def full_name(self, employee):
        return employee.user.get_full_name() or employee.user.get_username()

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


# --- Страница пользователя: роль выбирается здесь же ---

class EmployeeInline(admin.StackedInline):
    model = Employee
    fields = ["role"]
    extra = 1
    max_num = 1
    can_delete = False


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # Обычная страница пользователя + блок Employee с выбором роли.
    # После сохранения разрешения роли появляются в окне «User permissions».
    inlines = [EmployeeInline]
