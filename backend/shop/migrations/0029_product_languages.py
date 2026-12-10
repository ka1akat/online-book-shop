# T-6 (1NF): языки книги переезжают из JSON-списка products.available_languages
# в отдельную таблицу product_languages — одна строка = одна книга + один язык.

import django.db.models.deletion
from django.db import migrations, models


def copy_json_to_rows(apps, schema_editor):
    """Каждый язык из JSON-списка становится строкой. Порядок сохраняется, повторы убираются."""
    Product = apps.get_model("shop", "Product")
    ProductLanguage = apps.get_model("shop", "ProductLanguage")
    rows = []
    for product in Product.objects.order_by("product_id"):
        seen = []
        for name in product.available_languages or []:
            name = str(name).strip()[:30]
            if name and name not in seen:
                seen.append(name)
        rows.extend(ProductLanguage(product_id=product.pk, language=name) for name in seen)
    ProductLanguage.objects.bulk_create(rows)


def copy_rows_to_json(apps, schema_editor):
    """Откат: собираем строки обратно в JSON-список (в том же порядке)."""
    Product = apps.get_model("shop", "Product")
    ProductLanguage = apps.get_model("shop", "ProductLanguage")
    languages = {}
    for row in ProductLanguage.objects.order_by("id"):
        languages.setdefault(row.product_id, []).append(row.language)
    for product_id, names in languages.items():
        Product.objects.filter(pk=product_id).update(available_languages=names)


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0028_drop_legacy_columns'),
    ]

    operations = [
        migrations.CreateModel(
            name='ProductLanguage',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('language', models.CharField(max_length=30)),
                ('product', models.ForeignKey(db_column='product_id', on_delete=django.db.models.deletion.CASCADE, related_name='languages', to='shop.product')),
            ],
            options={
                'db_table': 'product_languages',
                'ordering': ['id'],
                'constraints': [models.UniqueConstraint(fields=('product', 'language'), name='one_row_per_book_language')],
            },
        ),
        migrations.RunPython(copy_json_to_rows, copy_rows_to_json),
        migrations.RemoveField(
            model_name='product',
            name='available_languages',
        ),
    ]
