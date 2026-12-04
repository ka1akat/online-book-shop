"""API страницы сотрудника (/staff на сайте). Каждая роль получает только свои разделы."""

from rest_framework import status
from rest_framework.authentication import BaseAuthentication, BasicAuthentication, SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from . import analytics
from .models import Order
from .permissions import HasRole, get_role
from .services import ShopError
from .shipping import next_status, set_delivery_status
from .views import user_from_token


class BearerTokenAuthentication(BaseAuthentication):
    """Токен сайта (Authorization: Bearer ...), который выдаёт /api/login/."""

    def authenticate(self, request):
        user = user_from_token(request)
        return (user, None) if user else None

    def authenticate_header(self, request):
        return "Bearer"  # без входа ответ 401, а не 403


# Токен сайта, сессия админки или логин/пароль (Postman)
STAFF_AUTHENTICATION = [BearerTokenAuthentication, SessionAuthentication, BasicAuthentication]

# Раздел -> кто его видит. admin видит всё. Склад не видит заказы: в них адреса покупателей.
SECTIONS = {
    "sales": ["manager", "finance"],
    "delivery": ["manager", "support"],
    "stock": ["manager", "warehouse"],
    "tickets": ["manager", "support"],
}


class IsStaffRole(HasRole):
    allowed_roles = ["manager", "finance", "support", "warehouse"]


class IsDeliveryStaff(HasRole):
    allowed_roles = SECTIONS["delivery"]


@api_view(["GET"])
@authentication_classes(STAFF_AUTHENTICATION)
@permission_classes([IsStaffRole])
def dashboard_view(request):
    """GET /api/staff/dashboard/?month=2026-12 — все цифры страницы одним запросом."""
    try:
        month = analytics.parse_month(request.query_params.get("month"))
    except ValueError:
        return Response({"month": "Use YYYY-MM format."}, status=status.HTTP_400_BAD_REQUEST)

    role = get_role(request.user)
    data = {"role": role, "month": month.strftime("%Y-%m")}
    if role in SECTIONS["sales"] + ["admin"]:
        data["sales"] = {
            "summary": analytics.summary(month),
            "by_month": analytics.revenue_by_month(month),
            "categories": analytics.sales_by_category(month),
            "best_sellers": analytics.best_sellers(month),
        }
    if role in SECTIONS["delivery"] + ["admin"]:
        data["delivery"] = analytics.delivery_counts()
    if role in SECTIONS["stock"] + ["admin"]:
        data["stock"] = {"low": analytics.low_stock(), "waiting": analytics.waiting_demand()}
    if role in SECTIONS["tickets"] + ["admin"]:
        data["tickets"] = analytics.ticket_counts()
    return Response(data)


def delivery_row(order):
    return {
        "order_id": order.order_id,
        "order_date": order.order_date,
        "customer_name": order.contact_name,
        "phone": order.contact_phone,
        "address": str(order.address) if order.address else "",
        "books": [{"product_name": i.product.product_name, "quantity": i.quantity} for i in order.items.all()],
        "total": order.total,
        "delivery_status": order.delivery_status,
        "next_status": next_status(order.delivery_status),
    }


def delivery_orders():
    return Order.objects.select_related("customer", "address").prefetch_related("items__product")


@api_view(["GET"])
@authentication_classes(STAFF_AUTHENTICATION)
@permission_classes([IsDeliveryStaff])
def delivery_orders_view(request):
    """GET /api/staff/orders/?status=packed — оплаченные заказы на этом шаге доставки (старые сверху)."""
    step = request.query_params.get("status", Order.DeliveryStatus.PROCESSING)
    if step not in Order.DeliveryStatus.values:
        return Response({"status": "Unknown delivery status."}, status=status.HTTP_400_BAD_REQUEST)
    # Доставленных со временем становится много: показываем последние 50, новые сверху
    ordering = "-order_date" if step == Order.DeliveryStatus.DELIVERED else "order_date"
    orders = delivery_orders().filter(status=Order.Status.PAID, delivery_status=step).order_by(ordering)[:50]
    return Response([delivery_row(order) for order in orders])


@api_view(["POST"])
@authentication_classes(STAFF_AUTHENTICATION)
@permission_classes([IsDeliveryStaff])
def delivery_status_view(request, order_id):
    """POST {"status": "packed"} — перевести заказ на следующий шаг доставки."""
    try:
        set_delivery_status(order_id, request.data.get("status"), request.user)
    except ShopError as e:
        return Response({"detail": e.message}, status=e.status_code)
    return Response(delivery_row(delivery_orders().get(pk=order_id)))
