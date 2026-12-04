"""Расчёты для страницы сотрудника (/staff на сайте).

Продажа = заказ с успешным платежом (PAYMENTS.status = success) в выбранном месяце.
Возвращённый платёж получает статус refunded, поэтому в выручку не попадает.
"""

from datetime import date

from django.db.models import Count, F, Sum
from django.utils import timezone

from .models import Order, OrderItem, Payment, Product, StockRequest, SupportTicket

LOW_STOCK_LIMIT = 10  # «заканчивается» — меньше 10 штук на складе


def parse_month(raw):
    """'2026-11' -> date(2026, 11, 1); пусто -> текущий месяц. Неверный формат -> ValueError."""
    raw = (raw or "").strip()
    return date.fromisoformat(f"{raw}-01") if raw else timezone.localdate().replace(day=1)


def shift_month(month, delta):
    """Первое число месяца на delta месяцев раньше (delta < 0) или позже."""
    index = month.year * 12 + month.month - 1 + delta
    return date(index // 12, index % 12 + 1, 1)


def payments_of(month):
    return Payment.objects.filter(
        status=Payment.Status.SUCCESS, paid_at__year=month.year, paid_at__month=month.month
    )


def items_of(month):
    """Строки заказов, оплаченных в этом месяце."""
    return OrderItem.objects.filter(order_id__in=payments_of(month).values("order_id"))


def summary(month):
    """Выручка — сколько денег пришло: книги минус скидки плюс доставка."""
    totals = payments_of(month).aggregate(revenue=Sum("amount"), orders=Count("order_id", distinct=True))
    revenue, orders = round(totals["revenue"] or 0), totals["orders"]
    return {
        "revenue": revenue,
        "orders": orders,
        "books_sold": items_of(month).aggregate(n=Sum("quantity"))["n"] or 0,
        "average_order": round(revenue / orders) if orders else 0,
    }


def revenue_by_month(month, months=6):
    """Выручка за последние months месяцев, заканчивая выбранным."""
    return [
        {"month": current.strftime("%Y-%m"), "revenue": summary(current)["revenue"]}
        for current in (shift_month(month, delta) for delta in range(1 - months, 1))
    ]


def sales_by_category(month):
    """Продажи книг по категориям: по цене книг, без скидок и доставки (как отчёт monthly-sales)."""
    rows = (
        items_of(month)
        .values(category_name=F("product__category__category_name"))
        .annotate(units_sold=Sum("quantity"), revenue=Sum(F("quantity") * F("unit_price")))
        .order_by("-revenue", "category_name")
    )
    return [{**row, "revenue": round(row["revenue"])} for row in rows]


def best_sellers(month, limit=10):
    return list(
        items_of(month)
        .values("product_id", product_name=F("product__product_name"))
        .annotate(copies_sold=Sum("quantity"))
        .order_by("-copies_sold", "product_name")[:limit]
    )


def low_stock():
    """Книги, которых меньше LOW_STOCK_LIMIT штук; сначала те, что закончились."""
    return list(
        Product.objects.filter(stock_quantity__lt=LOW_STOCK_LIMIT)
        .order_by("stock_quantity", "product_name")
        .values("product_id", "product_name", "stock_quantity")
    )


def waiting_demand(limit=10):
    """Книги, которые покупатели ждут сейчас (лист ожидания, ещё не уведомлены)."""
    return list(
        StockRequest.objects.filter(notified=False)
        .values("product_id", product_name=F("product__product_name"))
        .annotate(waiting=Count("request_id"))
        .order_by("-waiting", "product_name")[:limit]
    )


def delivery_counts():
    """Сколько оплаченных заказов сейчас на каждом шаге доставки."""
    rows = Order.objects.filter(status=Order.Status.PAID).values_list("delivery_status").annotate(n=Count("pk"))
    return {status: 0 for status in Order.DeliveryStatus.values} | dict(rows)


def ticket_counts():
    open_tickets = SupportTicket.objects.exclude(status=SupportTicket.Status.CLOSED)
    return {"open": open_tickets.count(), "overdue": open_tickets.filter(due_at__lt=timezone.now()).count()}
