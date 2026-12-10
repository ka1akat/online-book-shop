# T-2, шаг 2: адрес у заказа обязателен (orders.address_id NOT NULL).

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0030_old_orders_get_address'),
    ]

    operations = [
        migrations.AlterField(
            model_name='order',
            name='address',
            field=models.ForeignKey(db_column='address_id', on_delete=django.db.models.deletion.PROTECT, related_name='orders', to='shop.address'),
        ),
    ]
