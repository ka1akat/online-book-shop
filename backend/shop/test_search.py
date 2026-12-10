"""Поиск в каталоге по трём типам данных: название книги, автор, категория.

Требование финального экзамена: Search Function - accurate search across 2-3 data types.
"""

from rest_framework.test import APITestCase

from .models import Category
from .test_helpers import make_product


class CatalogSearchTests(APITestCase):
    def setUp(self):
        fantasy = Category.objects.create(category_name="Fantasy")
        history = Category.objects.create(category_name="History")
        make_product(product_id="P-2001", product_name="The Hobbit", author="J. R. R. Tolkien",
                     category=fantasy, price=5000, stock_quantity=3)
        make_product(product_id="P-2002", product_name="Sapiens", author="Yuval Noah Harari",
                     category=history, price=6000, stock_quantity=3)
        make_product(product_id="P-2003", product_name="Abai Zholy", author="Mukhtar Auezov",
                     category=history, price=4500, stock_quantity=3)

    def search(self, text):
        r = self.client.get("/api/products/", {"search": text})
        self.assertEqual(r.status_code, 200, r.data)
        return sorted(book["product_id"] for book in r.data)

    def test_search_by_book_title(self):
        self.assertEqual(self.search("hobbit"), ["P-2001"])

    def test_search_by_author(self):
        self.assertEqual(self.search("auezov"), ["P-2003"])

    def test_search_by_category(self):
        # «history» нет ни в названии, ни в авторе - книги находятся по категории
        self.assertEqual(self.search("history"), ["P-2002", "P-2003"])

    def test_search_without_matches_returns_empty_list(self):
        self.assertEqual(self.search("zzz-no-such-book"), [])
