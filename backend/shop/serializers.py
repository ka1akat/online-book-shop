from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Avg
from django.db import transaction
from rest_framework import serializers

from .models import Address, Category, DeliveryEvent, Order, OrderItem, Payment, Product, Review, StockRequest, StoreReview, SupportTicket, TicketMessage
from .services import available_quantity


class ProductSerializer(serializers.ModelSerializer):
    # Языки хранятся в таблице PRODUCT_LANGUAGES, а в API это всё тот же список строк
    available_languages = serializers.ListField(
        child=serializers.CharField(max_length=30), required=False, max_length=10
    )
    # Поле, которого нет в таблице: считаем, сколько можно купить с учётом броней
    available = serializers.SerializerMethodField()
    category_id = serializers.PrimaryKeyRelatedField(
        source="category", queryset=Category.objects.all(), required=True, allow_null=False
    )
    # Средняя оценка и число отзывов. Их считает база (annotate во views.py)
    avg_rating = serializers.SerializerMethodField()
    review_count = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "product_id", "product_name", "author", "description", "page_count", "edition_info", "available_languages", "publication_year", "category_id", "category_name",
            "price", "stock_quantity", "available", "last_updated", "cover_url",
            "avg_rating", "review_count",
        ]

    category_name = serializers.CharField(source="category.category_name", read_only=True, allow_null=True)

    # Книга и её языки сохраняются вместе: либо всё, либо ничего
    @transaction.atomic
    def create(self, validated_data):
        languages = validated_data.pop("available_languages", [])
        product = super().create(validated_data)
        product.set_languages(languages)
        return product

    @transaction.atomic
    def update(self, instance, validated_data):
        languages = validated_data.pop("available_languages", None)
        product = super().update(instance, validated_data)
        if languages is not None:  # языки не прислали — оставляем как были
            product.set_languages(languages)
        return product

    def get_available(self, product):
        return max(available_quantity(product), 0)

    def get_avg_rating(self, product):
        # Если список пришёл без annotate (например, low-stock), считаем отдельным запросом
        if hasattr(product, "avg_rating"):
            value = product.avg_rating
        else:
            value = product.reviews.aggregate(avg=Avg("rating"))["avg"]
        return round(value, 1) if value is not None else None

    def get_review_count(self, product):
        if hasattr(product, "review_count"):
            return product.review_count
        return product.reviews.count()

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        return value

    def validate_stock_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError("Stock quantity cannot be negative.")
        return value


class ReviewSerializer(serializers.ModelSerializer):
    """Отзыв, который видят все: имя автора, звёзды, текст, дата."""

    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    # is_mine = true, если отзыв написал тот, кто сейчас смотрит страницу.
    # Email автора наружу не отдаём, только этот флажок.
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ["review_id", "customer_name", "rating", "comment", "created_at", "updated_at", "is_mine"]

    def get_is_mine(self, review):
        return review.customer.email == self.context.get("email")


class ReviewInputSerializer(serializers.Serializer):
    """Проверка того, что прислал Angular при добавлении отзыва."""

    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class StoreReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = StoreReview
        fields = ["review_id", "customer_name", "rating", "comment", "created_at", "updated_at", "is_mine"]

    def get_is_mine(self, review):
        return review.customer.email == self.context.get("email")


class StoreReviewInputSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.product_name", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["order_item_id", "product_id", "product_name", "quantity", "unit_price"]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["payment_id", "transaction_id", "amount", "status", "paid_at"]


class DeliveryEventSerializer(serializers.ModelSerializer):
    """Шаг доставки. Какой сотрудник его отметил, покупателю не показываем."""

    class Meta:
        model = DeliveryEvent
        fields = ["status", "changed_at"]


class OrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="contact_name", read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    delivery_fee = serializers.IntegerField(read_only=True)
    address = serializers.SerializerMethodField()
    promo_code = serializers.CharField(source="promo_code.code", default=None, read_only=True)
    delivery_status = serializers.SerializerMethodField()
    delivery_events = DeliveryEventSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "order_id", "public_code", "customer_id", "customer_name", "order_date", "status",
            "reserved_until", "total", "delivery_fee", "items", "payments", "delivery_method", "address",
            "promo_code", "discount_amount", "delivery_status", "delivery_events",
        ]

    def get_delivery_status(self, order):
        # До оплаты и после отмены доставки нет
        return order.delivery_status if order.status == Order.Status.PAID else None

    def get_address(self, order):
        if not order.address_id:
            return None
        return AddressSerializer(order.address).data


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["category_id", "category_name", "description"]


class AddressSerializer(serializers.ModelSerializer):
    full_address = serializers.SerializerMethodField()

    class Meta:
        model = Address
        fields = ["address_id", "city", "full_address", "within_city", "entrance", "apartment", "intercom_code", "floor", "is_default"]

    def get_full_address(self, address):
        return address.full_address


class AddressCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    city = serializers.CharField(max_length=100)
    full_address = serializers.CharField(max_length=300)
    within_city = serializers.BooleanField(default=True)
    entrance = serializers.CharField(max_length=30, required=False, allow_blank=True)
    apartment = serializers.CharField(max_length=30, required=False, allow_blank=True)
    intercom_code = serializers.CharField(max_length=30, required=False, allow_blank=True)
    floor = serializers.CharField(max_length=30, required=False, allow_blank=True)
    is_default = serializers.BooleanField(default=True)


# --- Проверка входящих данных (то, что присылает Angular) ---

class CustomerInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=100)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)


class AddressInputSerializer(serializers.Serializer):
    city = serializers.CharField(max_length=100)
    full_address = serializers.CharField(max_length=300)
    within_city = serializers.BooleanField()
    entrance = serializers.CharField(max_length=30, required=False, allow_blank=True)
    apartment = serializers.CharField(max_length=30, required=False, allow_blank=True)
    intercom_code = serializers.CharField(max_length=30, required=False, allow_blank=True)
    floor = serializers.CharField(max_length=30, required=False, allow_blank=True)


class ItemInputSerializer(serializers.Serializer):
    product_id = serializers.CharField(max_length=6)
    quantity = serializers.IntegerField(min_value=1)


class CreateOrderSerializer(serializers.Serializer):
    customer = CustomerInputSerializer()
    items = ItemInputSerializer(many=True, allow_empty=False)
    delivery_method = serializers.ChoiceField(choices=Order.DeliveryMethod.choices, default=Order.DeliveryMethod.DELIVERY)
    address = AddressInputSerializer(required=False)
    saved_address_id = serializers.IntegerField(required=False, min_value=1)
    save_address = serializers.BooleanField(required=False, default=False)
    promo_code = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if not attrs.get("address") and not attrs.get("saved_address_id"):
            raise serializers.ValidationError({"address": "Address is required for delivery."})
        if attrs.get("address") and attrs.get("saved_address_id"):
            raise serializers.ValidationError({"address": "Choose a saved address or enter a new one."})
        return attrs


class PromoCheckSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=20)
    items = ItemInputSerializer(many=True, allow_empty=False)


class PayOrderSerializer(serializers.Serializer):
    card_number = serializers.CharField(max_length=25)


class RegisterSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        email = value.lower()
        if User.objects.filter(username=email).exists():
            raise serializers.ValidationError("This email is already registered.")
        return email

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)
        return value

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=validated_data["full_name"],
        )


class LoginSerializer(serializers.Serializer):
    # Почта покупателя или логин сотрудника (demo_manager), поэтому не EmailField
    email = serializers.CharField(max_length=254)
    password = serializers.CharField(write_only=True)

class SupportRequestSerializer(serializers.Serializer):
    """Что присылает Angular, когда покупатель пишет в поддержку."""

    # Заказ можно указать секретным кодом (страница заказа) или номером + email (как раньше)
    order_code = serializers.UUIDField(required=False)
    order_id = serializers.IntegerField(min_value=1, required=False)
    topic = serializers.ChoiceField(choices=SupportTicket.Topic.choices)
    # Пустой и короткий текст разрешаем на уровне поля: понятное сообщение дает check_support_message
    message = serializers.CharField(max_length=1000, allow_blank=True)
    # Нужен, только если заказ указан номером и покупатель не вошёл: вошедшего узнаём по токену
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate(self, attrs):
        if "order_code" not in attrs and "order_id" not in attrs:
            raise serializers.ValidationError({"order_code": "Order is required."})
        return attrs


class SupportTicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["ticket_id", "order_id", "topic", "status", "created_at"]


class TicketMessageSerializer(serializers.ModelSerializer):
    """Одно сообщение переписки. Какой именно сотрудник ответил, покупателю не показываем."""

    class Meta:
        model = TicketMessage
        fields = ["message_id", "author", "text", "created_at"]


class CustomerTicketSerializer(serializers.ModelSerializer):
    """Обращение глазами покупателя: тема, статус и вся переписка.

    Внутренние данные (кто из сотрудников обработал, срок ответа) покупателю не отдаём."""

    order_code = serializers.UUIDField(source="order.public_code", read_only=True)
    messages = TicketMessageSerializer(many=True, read_only=True)

    class Meta:
        model = SupportTicket
        fields = [
            "ticket_id", "order_id", "order_code", "topic", "message", "status",
            "created_at", "staff_reply", "replied_at", "messages",
        ]


class TicketMessageInputSerializer(serializers.Serializer):
    """Покупатель дописывает в обращение. Понятную ошибку по тексту даёт check_support_message."""

    message = serializers.CharField(max_length=1000, allow_blank=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages)
        return value


class StockRequestSerializer(serializers.ModelSerializer):
    """Одна строка листа ожидания: какую книгу ждёт покупатель и вернулась ли она."""

    product_id = serializers.CharField(source="product.product_id", read_only=True)
    product_name = serializers.CharField(source="product.product_name", read_only=True)
    author = serializers.CharField(source="product.author", read_only=True)
    in_stock = serializers.SerializerMethodField()

    class Meta:
        model = StockRequest
        fields = [
            "request_id", "product_id", "product_name", "author",
            "requested_at", "notified", "notified_at", "is_read", "in_stock",
        ]

    def get_in_stock(self, stock_request):
        return stock_request.product.stock_quantity > 0


class NotifyInputSerializer(serializers.Serializer):
    # Нужен, только если покупатель не вошёл: вошедшего узнаём по токену
    email = serializers.EmailField(required=False, allow_blank=True)


class WishlistInputSerializer(serializers.Serializer):
    product_id = serializers.CharField(max_length=6)


class PreferencesInputSerializer(serializers.Serializer):
    # Любимые категории покупателя: [1, 3]. Пустой список — сбросить выбор
    category_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), allow_empty=True)

