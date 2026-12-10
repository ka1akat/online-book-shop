"""T-6 (1NF): языки книги хранятся в таблице product_languages, по строке на язык.

API отдаёт их тем же списком available_languages, поэтому сайт не меняется.
"""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from shop.models import Employee, Product, ProductLanguage
from shop.test_helpers import default_category, make_product


class ProductLanguageTests(TestCase):
    def setUp(self):
        self.book = make_product(product_id="P-7001", product_name="Abai", author="Abai", price=3000, stock_quantity=5)

    def test_api_returns_languages_in_saved_order(self):
        self.book.set_languages(["Kazakh", "Russian", "English"])
        r = self.client.get("/api/products/P-7001/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["available_languages"], ["Kazakh", "Russian", "English"])

    def test_set_languages_replaces_and_skips_duplicates(self):
        self.book.set_languages(["English", "Russian"])
        self.book.set_languages(["Russian", " Russian ", "", "Kazakh"])
        self.assertEqual(self.book.available_languages, ["Russian", "Kazakh"])
        self.assertEqual(ProductLanguage.objects.filter(product=self.book).count(), 2)

    def test_same_language_twice_is_blocked_by_database(self):
        ProductLanguage.objects.create(product=self.book, language="English")
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProductLanguage.objects.create(product=self.book, language="English")

    def test_deleting_book_deletes_its_languages(self):
        self.book.set_languages(["English"])
        self.book.delete()
        self.assertFalse(ProductLanguage.objects.exists())

    def test_warehouse_creates_book_with_languages(self):
        user = get_user_model().objects.create_user("warehouse", password="x", is_staff=True)
        Employee.objects.create(user=user, role="warehouse")
        self.client.force_login(user)
        r = self.client.post("/api/products/", {
            "product_id": "P-7002", "product_name": "New book", "author": "A",
            "category_id": default_category().pk, "price": "2000", "stock_quantity": 3,
            "available_languages": ["Russian", "English"],
        }, content_type="application/json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Product.objects.get(pk="P-7002").available_languages, ["Russian", "English"])


class LanguagesMigrationTests(TransactionTestCase):
    """0029 переносит JSON-список в строки таблицы и умеет откатываться обратно."""

    before = [("shop", "0028_drop_legacy_columns")]
    after = [("shop", "0029_product_languages")]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_json_list_becomes_rows_and_back(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old = executor.loader.project_state(self.before).apps
        Category, OldProduct = old.get_model("shop", "Category"), old.get_model("shop", "Product")
        category = Category.objects.create(category_name="Old")
        OldProduct.objects.create(
            product_id="P-7101", product_name="Old book", author="A", price=1000, stock_quantity=1,
            category=category, available_languages=["Russian", "English", "Russian"],
        )

        executor = MigrationExecutor(connection)
        executor.migrate(self.after)
        new = executor.loader.project_state(self.after).apps
        rows = new.get_model("shop", "ProductLanguage").objects.filter(product_id="P-7101").order_by("id")
        self.assertEqual([r.language for r in rows], ["Russian", "English"])

        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        back = executor.loader.project_state(self.before).apps
        self.assertEqual(back.get_model("shop", "Product").objects.get(pk="P-7101").available_languages, ["Russian", "English"])
