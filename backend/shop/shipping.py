"""Статус доставки: processing -> packed -> shipped -> delivered."""

from django.db import transaction

from .models import DeliveryEvent, Employee, Order
from .services import ShopError

STEPS = list(Order.DeliveryStatus.values)


def next_status(current):
    """Следующий шаг доставки или None, если заказ уже у покупателя."""
    index = STEPS.index(current) + 1
    return STEPS[index] if index < len(STEPS) else None


@transaction.atomic
def set_delivery_status(order_id, new_status, user):
    """Сотрудник переводит оплаченный заказ на следующий шаг. Пропустить шаг или вернуться нельзя."""
    # Блокируем строку: двойной клик не продвинет заказ на два шага
    order = Order.objects.select_for_update().filter(pk=order_id).first()
    if order is None:
        raise ShopError("Order not found.", 404)
    if order.status != Order.Status.PAID:
        raise ShopError("Only a paid order can be delivered.", 409)
    if new_status is None or new_status != next_status(order.delivery_status):
        raise ShopError("The delivery status has already changed. Please refresh the page.", 409)

    order.delivery_status = new_status
    order.save(update_fields=["delivery_status"])
    DeliveryEvent.objects.create(
        order=order, status=new_status, employee=Employee.objects.filter(user=user).first()
    )
    return order
