"""Shared helpers for the test suite.

DEF-03 (test report week 12-13): after `Product.category` became NOT NULL
(migration 0011, requirement FR-04), every test that created a product without
a category failed with ``NOT NULL constraint failed: products.category_id``.
Instead of repeating the same category setup in 8 files, tests call
``make_product()`` which fills in a default category when none is given.
"""
from shop.models import Address, Category, Customer, Product

DEFAULT_CATEGORY_NAME = "Test category"


def default_category() -> Category:
    """One shared category for tests that do not care which category a book has."""
    category, _ = Category.objects.get_or_create(category_name=DEFAULT_CATEGORY_NAME)
    return category


def make_address(customer: Customer) -> Address:
    """T-2: orders.address_id is NOT NULL, so every test order needs an address."""
    return Address.objects.create(customer=customer, city="Almaty", full_address="Abay Ave 1", is_saved=False)


def make_product(**fields) -> Product:
    """Create a Product for a test; `category` is optional (FR-04 makes it required in the DB)."""
    fields.setdefault("category", default_category())
    return Product.objects.create(**fields)
