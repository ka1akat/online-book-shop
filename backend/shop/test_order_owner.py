"""Заказ без входа на чужую почту не должен менять данные того покупателя."""

from rest_framework.test import APITestCase

from .models import Address, Customer, Order
from .test_helpers import make_product

EMAIL = "owner@test.kz"


class OrderOwnerTests(APITestCase):
    def setUp(self):
        make_product(product_id="P-9001", product_name="Book", author="A", price=5000, stock_quantity=20)
        self.token = self.client.post("/api/register/", {
            "full_name": "Owner", "email": EMAIL, "password": "StrongPass123!",
        }, format="json").data["token"]
        self.owner = Customer.objects.create(email=EMAIL, full_name="Owner", phone="+77010000001")
        self.home = Address.objects.create(
            customer=self.owner, city="Almaty", full_address="Home 1", is_saved=True, is_default=True
        )

    def order(self, **headers):
        return self.client.post("/api/orders/", {
            "customer": {"full_name": "Stranger", "email": EMAIL, "phone": "+77019999999"},
            "items": [{"product_id": "P-9001", "quantity": 1}],
            "address": {"city": "Astana", "full_address": "Other 2", "within_city": True},
            "save_address": True,
        }, format="json", **headers)

    def test_guest_cannot_change_customer_or_saved_addresses(self):
        r = self.order()
        self.assertEqual(r.status_code, 201, r.data)
        self.owner.refresh_from_db()
        self.home.refresh_from_db()
        self.assertEqual((self.owner.full_name, self.owner.phone), ("Owner", "+77010000001"))
        self.assertTrue(self.home.is_default)
        self.assertEqual(self.owner.addresses.filter(is_saved=True).count(), 1)

        # В заказе остаётся то, что ввёл гость; имя настоящего владельца ему не показываем
        self.assertEqual(r.data["customer_name"], "Stranger")
        order = Order.objects.get(pk=r.data["order_id"])
        self.assertEqual(order.contact_phone, "+77019999999")

    def test_owner_updates_own_data(self):
        self.assertEqual(self.order(HTTP_AUTHORIZATION=f"Bearer {self.token}").status_code, 201)
        self.owner.refresh_from_db()
        self.home.refresh_from_db()
        self.assertEqual(self.owner.phone, "+77019999999")
        self.assertFalse(self.home.is_default)
        self.assertEqual(self.owner.addresses.filter(is_saved=True).count(), 2)
