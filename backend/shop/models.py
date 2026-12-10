import uuid

from django.db import models
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator

class Employee(models.Model):
    ROLES = [
        ("warehouse", "Warehouse"),
        ("finance", "Finance"),
        ("support", "Support"),
        ("manager", "Manager"),
        ("admin", "Admin"),
    ]
    employee_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    is_active = models.BooleanField(default=True)
    role = models.CharField(max_length=20, choices=ROLES)

    def save(self, *args, **kwargs):
        if self.user_id:
            # сотрудник с ролью автоматически получает доступ в админку
            if not self.user.is_staff:
                self.user.is_staff = True
                self.user.save(update_fields=["is_staff"])
            self.is_active = self.user.is_active
        super().save(*args, **kwargs)
        if self.user_id and self.role:
            # разрешения Django подбираются по роли
            from .permissions import permissions_for_role
            self.user.user_permissions.set(permissions_for_role(self.role))

    def __str__(self):
        return f"{self.user.username} ({self.role})"
class Customer(models.Model):
    """CUSTOMERS — кто покупает."""

    customer_id = models.AutoField(primary_key=True)  # PK, номер ставится автоматически
    full_name = models.CharField(max_length=100)  # обязательное поле
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(max_length=100, unique=True)  # UNIQUE: два одинаковых email нельзя
    registered_at = models.DateField(auto_now_add=True)  # дата ставится сама
    # Любимые категории, которые покупатель выбрал сам в кабинете ("For you").
    # M:N: у покупателя много категорий, у категории много покупателей -> отдельная таблица
    favorite_categories = models.ManyToManyField(
        "Category", blank=True, related_name="fans", db_table="customer_favorite_categories"
    )
    # Фото покупателя для кабинета. Хранится прямо в базе как data URL (маленькая JPEG до ~100 КБ):
    # на бесплатном Render файлы на диске стираются при каждом перезапуске, а база остаётся.
    avatar = models.TextField(blank=True, default="")

    class Meta:
        db_table = "customers"

    def __str__(self):
        return f"{self.full_name} ({self.email})"


class Address(models.Model):
    address_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="addresses")
    city = models.CharField(max_length=100)
    full_address = models.CharField(max_length=300, blank=True)
    apartment = models.CharField(max_length=30, blank=True)
    entrance = models.CharField(max_length=30, blank=True)
    floor = models.CharField(max_length=30, blank=True)
    intercom_code = models.CharField(max_length=30, blank=True)
    within_city = models.BooleanField(default=True)
    is_saved = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "addresses"

    def __str__(self):
        return f"{self.city}, {self.full_address}"


class Category(models.Model):
    category_id = models.AutoField(primary_key=True)
    category_name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "categories"

    def __str__(self):
        return self.category_name


class Product(models.Model):
    """PRODUCTS — какие книги продаём и сколько их на складе."""

    product_id = models.CharField(max_length=6, primary_key=True)  # PK, формат P-1001
    product_name = models.CharField(max_length=100)
    author = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    page_count = models.PositiveSmallIntegerField(null=True, blank=True)
    edition_info = models.CharField(max_length=120, blank=True, default="")
    publication_year = models.PositiveSmallIntegerField(null=True, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, db_column="category_id", related_name="products")
    price = models.DecimalField(max_digits=10, decimal_places=2)  # цена в KZT
    stock_quantity = models.IntegerField()  # сколько штук на складе
    # Обложка: файл сайта (/covers/P-1001.jpg из frontend/public/covers) или ссылка https://...
    # Пусто — сайт рисует цветную обложку с названием
    cover_url = models.CharField(max_length=300, blank=True, default="")
    last_updated = models.DateField(auto_now=True)  # обновляется при каждом сохранении

    class Meta:
        db_table = "products"
        constraints = [
            # CHECK: на складе не может быть меньше 0 книг
            models.CheckConstraint(
                condition=models.Q(stock_quantity__gte=0), name="stock_not_negative"
            ),
            # CHECK: цена больше 0
            models.CheckConstraint(condition=models.Q(price__gt=0), name="price_positive"),
        ]

    def __str__(self):
        return f"{self.product_id} {self.product_name}"

    # Языки издания лежат в PRODUCT_LANGUAGES (одна строка = один язык, 1NF).
    # Для API и сайта они по-прежнему выглядят списком: ["English", "Russian"]
    @property
    def available_languages(self):
        return [row.language for row in self.languages.all()]

    def set_languages(self, languages):
        """Заменяет языки книги. Порядок списка сохраняется (он же порядок на странице книги)."""
        self.languages.all().delete()
        unique = list(dict.fromkeys(name.strip() for name in languages if name.strip()))
        ProductLanguage.objects.bulk_create(ProductLanguage(product=self, language=name) for name in unique)


class ProductLanguage(models.Model):
    """PRODUCT_LANGUAGES — на каких языках есть книга. Раньше это был список в одной ячейке
    (products.available_languages), что нарушало 1NF: в ячейке должно быть одно значение."""

    id = models.AutoField(primary_key=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, db_column="product_id", related_name="languages")
    language = models.CharField(max_length=30)

    class Meta:
        db_table = "product_languages"
        ordering = ["id"]  # в том порядке, в каком языки добавили
        constraints = [
            # Один язык у книги записан только один раз
            models.UniqueConstraint(fields=["product", "language"], name="one_row_per_book_language"),
        ]

    def __str__(self):
        return f"{self.product_id}: {self.language}"


class PromoCode(models.Model):
    """PROMO_CODES — скидка в процентах на книги в заказе (на доставку не действует)."""

    promo_id = models.AutoField(primary_key=True)
    code = models.CharField(max_length=20, unique=True)  # хранится заглавными буквами: BOOK10
    discount_percent = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(90)]
    )
    min_order_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # минимальная сумма книг
    valid_until = models.DateTimeField(null=True, blank=True)  # пусто — без срока
    max_uses = models.PositiveIntegerField(null=True, blank=True)  # пусто — без лимита
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "promo_codes"
        constraints = [
            # CHECK: скидка от 1 до 90 процентов, бесплатных заказов не бывает
            models.CheckConstraint(
                condition=models.Q(discount_percent__gte=1) & models.Q(discount_percent__lte=90),
                name="promo_discount_1_to_90",
            ),
        ]

    def clean(self):
        # До проверки уникальности в форме админки: book10 и BOOK10 — один и тот же код
        self.code = (self.code or "").strip().upper()

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} (-{self.discount_percent}%)"


class Order(models.Model):
    """ORDERS — одна покупка одного покупателя."""

    class Status(models.TextChoices):
        RESERVED = "reserved"  # заказ создан, книги забронированы на 15 минут
        PAID = "paid"  # оплачен, склад уменьшен
        CANCELLED = "cancelled"  # бронь истекла или заказ отменён

    class DeliveryMethod(models.TextChoices):
        DELIVERY = "delivery", "Delivery"

    class DeliveryStatus(models.TextChoices):
        PROCESSING = "processing", "Processing"  # заказ оплачен, собираем
        PACKED = "packed", "Packed"  # собран, ждёт курьера
        SHIPPED = "shipped", "On the way"  # у курьера
        DELIVERED = "delivered", "Delivered"  # у покупателя

    DELIVERY_FEE_IN_CITY = 1000
    DELIVERY_FEE_OUTSIDE_CITY = 1500

    order_id = models.AutoField(primary_key=True)
    # Секретный код заказа: длинный случайный UUID. Страница заказа и оплата открываются по нему,
    # а не по номеру, поэтому чужой заказ нельзя подобрать перебором 1, 2, 3...
    public_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    # FK -> CUSTOMERS. PROTECT = ON DELETE RESTRICT: нельзя удалить покупателя, у которого есть заказы
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, db_column="customer_id", related_name="orders"
    )
    # Кому доставить: имя и телефон из формы этого заказа. Хранятся здесь, а не в CUSTOMERS, чтобы
    # заказ без входа не менял данные покупателя с такой же почтой
    recipient_name = models.CharField(max_length=100, blank=True, default="")
    recipient_phone = models.CharField(max_length=20, blank=True, default="")
    # T-2: у каждого заказа есть адрес (NOT NULL). PROTECT — адрес, на который был заказ, нельзя удалить
    address = models.ForeignKey("Address", on_delete=models.PROTECT, db_column="address_id", related_name="orders")
    delivery_method = models.CharField(max_length=10, choices=DeliveryMethod.choices, default=DeliveryMethod.DELIVERY)
    order_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RESERVED)
    reserved_until = models.DateTimeField()  # время заказа + 15 минут (BR-01)
    # Где посылка. Имеет смысл только для оплаченного заказа; меняется через shop/shipping.py
    delivery_status = models.CharField(
        max_length=12, choices=DeliveryStatus.choices, default=DeliveryStatus.PROCESSING
    )
    # FK -> PROMO_CODES. PROTECT: промокод, по которому покупали, удалить нельзя (его можно выключить)
    promo_code = models.ForeignKey(
        PromoCode, on_delete=models.PROTECT, null=True, blank=True, db_column="promo_id", related_name="orders"
    )
    # Скидка в тенге на момент покупки: старый заказ не меняется, если промокод потом изменят
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        db_table = "orders"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(delivery_status__in=["processing", "packed", "shipped", "delivered"]),
                name="delivery_status_valid",
            ),
            models.CheckConstraint(condition=models.Q(discount_amount__gte=0), name="discount_not_negative"),
        ]

    def __str__(self):
        return f"Order {self.order_id} ({self.status})"

    @property
    def contact_name(self):
        return self.recipient_name or self.customer.full_name  # у старых заказов получателя нет

    @property
    def contact_phone(self):
        return self.recipient_phone if self.recipient_name else self.customer.phone

    @property
    def total(self):
        items_total = sum(item.quantity * item.unit_price for item in self.items.all())
        return items_total - self.discount_amount + self.delivery_fee

    @property
    def delivery_fee(self):
        if not self.address_id:
            return 0
        # Доставка бесплатна, если сумма книг больше 10 000 тенге (правило в shop/delivery.py)
        from .delivery import is_free_delivery
        items_total = sum(item.quantity * item.unit_price for item in self.items.all())
        if is_free_delivery(items_total):
            return 0
        if self.address.within_city:
            return self.DELIVERY_FEE_IN_CITY
        return self.DELIVERY_FEE_OUTSIDE_CITY


class DeliveryEvent(models.Model):
    """DELIVERY_EVENTS — история доставки: когда и кто перевёл заказ в новый статус."""

    event_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, db_column="order_id", related_name="delivery_events"
    )
    status = models.CharField(max_length=12, choices=Order.DeliveryStatus.choices)
    # Пусто, если статус поставил сам сайт (после оплаты) или админ без роли сотрудника
    employee = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True,
        db_column="employee_id", related_name="delivery_events",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "delivery_events"
        ordering = ["changed_at", "event_id"]
        constraints = [
            # UNIQUE: каждый шаг доставки проходит один раз
            models.UniqueConstraint(fields=["order", "status"], name="one_event_per_delivery_status"),
        ]

    def __str__(self):
        return f"Order {self.order_id}: {self.status}"


class OrderItem(models.Model):
    """ORDER_ITEMS — какие книги лежат в заказе (bridge table для связи M:N)."""

    order_item_id = models.AutoField(primary_key=True)
    # FK -> ORDERS. CASCADE: если удалить сам заказ, его строки удаляются вместе с ним
    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, db_column="order_id", related_name="items"
    )
    # FK -> PRODUCTS. PROTECT: нельзя удалить книгу, которая есть в заказах
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, db_column="product_id", related_name="order_items"
    )
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)  # цена в момент покупки

    class Meta:
        db_table = "order_items"
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gte=1), name="quantity_at_least_1"),
        ]


class Payment(models.Model):
    """PAYMENTS — ответ банка. У одного заказа может быть несколько попыток (1:M)."""

    class Status(models.TextChoices):
        SUCCESS = "success"
        FAILED = "failed"
        REFUNDED = "refunded"
    class RefundReason(models.TextChoices):
        CHANGED_MIND = "changed_mind", "Customer changed mind"
        DEFECTIVE = "defective", "Defective item"
        OTHER = "other", "Other"

    payment_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(
        Order, on_delete=models.PROTECT, db_column="order_id", related_name="payments"
    )
    transaction_id = models.CharField(max_length=40, unique=True)  # UNIQUE: нет двойной обработки
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices)
    paid_at = models.DateTimeField(auto_now_add=True)
    
    refund_reason = models.CharField(max_length=20, choices=RefundReason.choices, blank=True)
    refunded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments"


class StockLog(models.Model):
    """STOCK_LOG — история каждого изменения склада (кто, на сколько, когда, почему)."""

    log_id = models.AutoField(primary_key=True)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, db_column="product_id", related_name="stock_logs"
    )
    change_amount = models.IntegerField()  # например -1 после продажи, +20 при поставке
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, null=True, blank=True, db_column="employee_id", related_name="stock_logs")
    changed_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=20)  # sale, delivery, correction

    class Meta:
        db_table = "stock_log"


class StockRequest(models.Model):
    request_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, db_column="customer_id", related_name="stock_requests")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, db_column="product_id", related_name="stock_requests")
    requested_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(default=False)  # true — книга снова появилась, покупателю показано уведомление
    notified_at = models.DateTimeField(null=True, blank=True)  # когда книга вернулась на склад
    is_read = models.BooleanField(default=False)  # покупатель открыл свои уведомления

    class Meta:
        db_table = "stock_requests"
        constraints = [models.UniqueConstraint(fields=["customer", "product"], name="unique_customer_product_stock_request")]


class Review(models.Model):
    """REVIEWS — отзыв и оценка покупателя на книгу. Их видят все посетители сайта."""

    review_id = models.AutoField(primary_key=True)
    # FK -> PRODUCTS. CASCADE: если книгу удалят, её отзывы удаляются вместе с ней
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, db_column="product_id", related_name="reviews"
    )
    # FK -> CUSTOMERS. Кто написал отзыв
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, db_column="customer_id", related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField()  # звёзды от 1 до 5
    comment = models.TextField(blank=True)  # текст отзыва, можно оставить пустым
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "reviews"
        constraints = [
            # CHECK: оценка только от 1 до 5
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5), name="rating_1_to_5"
            ),
            # UNIQUE: один покупатель пишет только один отзыв на одну книгу
            models.UniqueConstraint(fields=["customer", "product"], name="one_review_per_customer_book"),
        ]

    def __str__(self):
        return f"{self.product_id}: {self.rating}★ by {self.customer.full_name}"

class SupportTicket(models.Model):
    """SUPPORT_TICKETS — обращение покупателя в поддержку по его заказу."""

    class Topic(models.TextChoices):
        REFUND = "refund", "Refund"
        DELIVERY = "delivery", "Delivery"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"  # покупатель отправил, никто ещё не смотрел
        IN_PROGRESS = "in_progress", "In progress"  # сотрудник поддержки взял в работу
        CLOSED = "closed", "Closed"  # вопрос решён

    ticket_id = models.AutoField(primary_key=True)
    # FK -> ORDERS. PROTECT: заказ с обращениями удалить нельзя (история сохраняется)
    order = models.ForeignKey(
        Order, on_delete=models.PROTECT, db_column="order_id", related_name="support_tickets"
    )
    # FK -> CUSTOMERS. Берётся из заказа, поэтому подделать чужого покупателя нельзя
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, db_column="customer_id", related_name="support_tickets"
    )
    topic = models.CharField(max_length=20, choices=Topic.choices)
    message = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    # Кто из сотрудников взял обращение в работу или закрыл его
    handled_by = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True,
        db_column="employee_id", related_name="handled_tickets",
    )
    closed_at = models.DateTimeField(null=True, blank=True)
    # Последний ответ сотрудника поддержки (копия последнего сообщения поддержки, чтобы список
    # обращений и старый код не пришлось менять). Вся переписка лежит в TICKET_MESSAGES.
    staff_reply = models.TextField(blank=True, default="")
    replied_at = models.DateTimeField(null=True, blank=True)
    # «Ответить до»: внутренний срок для сотрудников. Ставится при создании обращения и при каждом
    # новом сообщении покупателя, сбрасывается, когда поддержка отвечает. Покупателю не показывается.
    due_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "support_tickets"
        constraints = [
            # CHECK: статус только из списка
            models.CheckConstraint(
                condition=models.Q(status__in=["open", "in_progress", "closed"]),
                name="ticket_status_valid",
            ),
        ]

    def __str__(self):
        return f"Ticket {self.ticket_id} ({self.topic}, {self.status})"



class TicketMessage(models.Model):
    """TICKET_MESSAGES — одно сообщение в переписке по обращению (покупателя или поддержки)."""

    class Author(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        SUPPORT = "support", "Support"

    message_id = models.AutoField(primary_key=True)
    # FK -> SUPPORT_TICKETS. Обращения не удаляются, поэтому переписка сохраняется
    ticket = models.ForeignKey(
        SupportTicket, on_delete=models.CASCADE, db_column="ticket_id", related_name="messages"
    )
    author = models.CharField(max_length=10, choices=Author.choices)
    # Какой сотрудник ответил (пусто для сообщений покупателя)
    employee = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True,
        db_column="employee_id", related_name="ticket_messages",
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ticket_messages"
        ordering = ["created_at", "message_id"]
        constraints = [
            # CHECK: автор только покупатель или поддержка
            models.CheckConstraint(
                condition=models.Q(author__in=["customer", "support"]),
                name="ticket_message_author_valid",
            ),
        ]

    def __str__(self):
        return f"#{self.message_id} ({self.author}) to ticket {self.ticket_id}"


class AuditLog(models.Model):
    """AUDIT_LOG — журнал действий сотрудников: кто, что и когда сделал. Записи не меняются и не удаляются."""

    class Action(models.TextChoices):
        TICKET_TAKEN = "ticket_taken", "Ticket taken into work"
        TICKET_REPLY = "ticket_reply", "Replied to ticket"
        TICKET_STATUS = "ticket_status", "Ticket status changed"
        TICKET_CLOSED = "ticket_closed", "Ticket closed"
        PAYMENT_REFUND = "payment_refund", "Payment refunded"

    log_id = models.AutoField(primary_key=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Сотрудник. SET_NULL: если сотрудника удалят, запись остаётся (логин хранится отдельно)
    employee = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True,
        db_column="employee_id", related_name="audit_entries",
    )
    actor = models.CharField(max_length=150)  # логин на момент действия
    action = models.CharField(max_length=30, choices=Action.choices)
    object_type = models.CharField(max_length=30)  # support_ticket, payment
    object_id = models.CharField(max_length=40)
    details = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        db_table = "audit_log"
        ordering = ["-created_at", "-log_id"]

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.actor}: {self.action} {self.object_type} {self.object_id}"


class StoreReview(models.Model):
    review_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, db_column="customer_id", related_name="store_reviews"
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "shop_store_reviews"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1) & models.Q(rating__lte=5),
                name="store_rating_1_to_5",
            ),
            models.UniqueConstraint(fields=["customer"], name="one_store_review_per_customer"),
        ]

    def __str__(self):
        return f"Store review {self.review_id}: {self.rating}/5"


class WishlistItem(models.Model):
    """WISHLIST — книги, которые покупатель отложил «на потом» (кнопка ♡)."""

    wishlist_item_id = models.AutoField(primary_key=True)
    # CASCADE: если покупателя или книгу удалят, строка из избранного тоже удаляется
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, db_column="customer_id", related_name="wishlist_items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, db_column="product_id", related_name="wishlist_items"
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "wishlist_items"
        ordering = ["-added_at"]
        constraints = [
            # UNIQUE: одну книгу нельзя добавить в избранное дважды
            models.UniqueConstraint(fields=["customer", "product"], name="unique_customer_product_wishlist"),
        ]

    def __str__(self):
        return f"{self.customer.email} ♡ {self.product_id}"
