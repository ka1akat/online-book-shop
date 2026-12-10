# T-2, шаг 1: у старых заказов без адреса появляется адрес-заглушка,
# чтобы в следующей миграции сделать orders.address_id обязательным (NOT NULL).
# Отдельная миграция: в PostgreSQL нельзя в одной транзакции менять строки и ALTER TABLE.

from django.db import migrations

PLACEHOLDER = "Address not recorded (old order)"


def give_old_orders_an_address(apps, schema_editor):
    Order = apps.get_model("shop", "Order")
    Address = apps.get_model("shop", "Address")
    for order in Order.objects.filter(address__isnull=True).order_by("order_id"):
        address = Address.objects.create(
            customer_id=order.customer_id,
            city="-",
            full_address=PLACEHOLDER,
            within_city=True,
            is_saved=False,  # заглушку не показываем покупателю в сохранённых адресах
            is_default=False,
        )
        Order.objects.filter(pk=order.pk).update(address=address)


def remove_placeholders(apps, schema_editor):
    """Откат: заказы снова без адреса, заглушки удаляются."""
    Order = apps.get_model("shop", "Order")
    Address = apps.get_model("shop", "Address")
    placeholders = Address.objects.filter(full_address=PLACEHOLDER, city="-", is_saved=False)
    Order.objects.filter(address__in=placeholders).update(address=None)
    placeholders.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0029_product_languages'),
    ]

    operations = [
        migrations.RunPython(give_old_orders_an_address, remove_placeholders),
    ]
