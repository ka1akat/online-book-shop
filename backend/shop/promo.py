"""Промокоды: проверка и расчёт скидки.

Скидка считается от суммы книг и не действует на доставку. Бесплатная доставка
(shop/delivery.py) по-прежнему зависит от суммы книг до скидки.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

from .models import Order, PromoCode
from .services import ShopError

# Заказы, которые «занимают» промокод. Отменённый заказ или истёкшая бронь его освобождают
ACTIVE_ORDERS = [Order.Status.RESERVED, Order.Status.PAID]


def find_promo(code, items_total, lock=False):
    """Промокод, который можно применить к этой сумме, иначе ShopError с понятной причиной."""
    promos = PromoCode.objects.select_for_update() if lock else PromoCode.objects
    promo = promos.filter(code=code.strip().upper(), is_active=True).first()
    if promo is None:
        raise ShopError("This promo code does not exist.", 404)
    if promo.valid_until and promo.valid_until <= timezone.now():
        raise ShopError("This promo code has expired.")
    if items_total < promo.min_order_total:
        raise ShopError(f"This promo code works for orders from {promo.min_order_total:.0f} ₸.")
    if promo.max_uses is not None and promo.orders.filter(status__in=ACTIVE_ORDERS).count() >= promo.max_uses:
        raise ShopError("This promo code has already been used up.", 409)
    return promo


def discount_for(promo, items_total):
    """Скидка в целых тенге."""
    return (Decimal(items_total) * promo.discount_percent / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def apply_promo(order, code):
    """Ставит скидку на новый заказ. Вызывается внутри транзакции create_order.

    Строка промокода блокируется: два покупателя не смогут одновременно взять последнее использование."""
    items_total = sum(item.quantity * item.unit_price for item in order.items.all())
    promo = find_promo(code, items_total, lock=True)
    if promo.orders.filter(customer=order.customer, status__in=ACTIVE_ORDERS).exists():
        raise ShopError("You have already used this promo code.", 409)
    order.promo_code = promo
    order.discount_amount = discount_for(promo, items_total)
    order.save(update_fields=["promo_code", "discount_amount"])
