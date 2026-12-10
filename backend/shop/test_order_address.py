"""T-2: у каждого заказа есть адрес (orders.address_id NOT NULL)
и удаление сохранённых адресов покупателем."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from shop.models import Address, Customer, Order
from shop.views import make_token

User = get_user_model()


class OrderNeedsAddressTests(TestCase):
    def test_order_without_address_is_rejected_by_database(self):
        customer = Customer.objects.create(full_name="Buyer", email="b@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.create(customer=customer, reserved_until=timezone.now())


class OldOrdersMigrationTests(TransactionTestCase):
    """0030 даёт старым заказам без адреса адрес-заглушку; откат возвращает как было."""

    before = [("shop", "0029_product_languages")]
    after = [("shop", "0031_order_address_required")]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_old_order_gets_placeholder_address(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old = executor.loader.project_state(self.before).apps
        OldCustomer, OldOrder, OldAddress = (old.get_model("shop", n) for n in ("Customer", "Order", "Address"))
        customer = OldCustomer.objects.create(full_name="Old Buyer", email="old@example.com")
        real = OldAddress.objects.create(customer=customer, city="Almaty", full_address="Abay 1")
        with_address = OldOrder.objects.create(customer=customer, address=real, reserved_until=timezone.now())
        without = OldOrder.objects.create(customer=customer, reserved_until=timezone.now())

        executor = MigrationExecutor(connection)
        executor.migrate(self.after)
        new = executor.loader.project_state(self.after).apps
        NewOrder = new.get_model("shop", "Order")
        self.assertEqual(NewOrder.objects.get(pk=with_address.pk).address_id, real.pk)
        placeholder = NewOrder.objects.get(pk=without.pk).address
        self.assertEqual(placeholder.customer_id, customer.pk)
        self.assertEqual(placeholder.full_address, "Address not recorded (old order)")
        self.assertFalse(placeholder.is_saved)  # покупатель не видит заглушку в сохранённых адресах

        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        back = executor.loader.project_state(self.before).apps
        self.assertIsNone(back.get_model("shop", "Order").objects.get(pk=without.pk).address_id)
        self.assertEqual(back.get_model("shop", "Address").objects.count(), 1)


class DeleteSavedAddressTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("aida", email="aida@example.com", password="pass-12345")
        self.customer = Customer.objects.create(full_name="Aida", email="aida@example.com")
        self.home = Address.objects.create(customer=self.customer, city="Almaty", full_address="Home", is_default=True)
        self.work = Address.objects.create(customer=self.customer, city="Almaty", full_address="Work")

    def delete(self, address, user=None):
        auth = {"HTTP_AUTHORIZATION": f"Bearer {make_token(user or self.user)}"} if user is not False else {}
        return self.client.delete(f"/api/addresses/{address.pk}/", **auth)

    def saved(self):
        r = self.client.get("/api/addresses/", {"email": "aida@example.com"},
                            HTTP_AUTHORIZATION=f"Bearer {make_token(self.user)}")
        return [a["full_address"] for a in r.json()]

    def test_owner_deletes_unused_address(self):
        self.assertEqual(self.delete(self.work).status_code, 204)
        self.assertFalse(Address.objects.filter(pk=self.work.pk).exists())
        self.assertEqual(self.saved(), ["Home"])

    def test_address_used_by_order_is_only_hidden(self):
        order = Order.objects.create(customer=self.customer, address=self.home,
                                     reserved_until=timezone.now() + timedelta(minutes=15))
        self.assertEqual(self.delete(self.home).status_code, 204)
        order.refresh_from_db()
        self.assertEqual(order.address.full_address, "Home")  # история заказа не пострадала
        self.assertEqual(self.saved(), ["Work"])

    def test_next_address_becomes_default(self):
        self.delete(self.home)
        self.work.refresh_from_db()
        self.assertTrue(self.work.is_default)

    def test_needs_login(self):
        self.assertEqual(self.delete(self.work, user=False).status_code, 401)
        self.assertTrue(Address.objects.filter(pk=self.work.pk).exists())

    def test_cannot_delete_someone_elses_address(self):
        stranger = User.objects.create_user("dana", email="dana@example.com", password="pass-12345")
        self.assertEqual(self.delete(self.work, user=stranger).status_code, 404)
        self.assertTrue(Address.objects.filter(pk=self.work.pk, is_saved=True).exists())
