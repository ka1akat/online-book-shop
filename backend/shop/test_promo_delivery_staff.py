"""Промокоды, статусы доставки и страница сотрудника."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Employee, Order, PromoCode
from .services import create_order, pay_order
from .test_helpers import make_product

CARD = "4111111111111111"
ADDRESS = {"city": "Almaty", "full_address": "Abay 10", "within_city": True}


def order_body(code="", email="buyer@test.kz"):
    return {
        "customer": {"full_name": "Buyer", "email": email}, "address": ADDRESS,
        "items": [{"product_id": "P-9001", "quantity": 1}], "promo_code": code,
    }


class PromoTests(APITestCase):
    def setUp(self):
        cache.clear()  # счётчики throttle
        make_product(product_id="P-9001", product_name="Book", author="A", price=5000, stock_quantity=20)
        self.promo = PromoCode.objects.create(code="book10", discount_percent=10)

    def buy(self, *args, **kwargs):
        return self.client.post("/api/orders/", order_body(*args, **kwargs), format="json")

    def test_discount_applies_to_books_not_delivery(self):
        r = self.buy("Book10 ")  # регистр и пробелы не важны
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data["promo_code"], Decimal(r.data["discount_amount"])), ("BOOK10", 500))
        self.assertEqual(Decimal(r.data["total"]), 5000 - 500 + 1000)
        paid = self.client.post(f"/api/orders/{r.data['public_code']}/pay/", {"card_number": CARD}, format="json")
        self.assertEqual(Decimal(paid.data["payments"][0]["amount"]), 5500)

    def test_order_without_code_is_unchanged(self):
        r = self.buy()
        self.assertEqual((r.data["promo_code"], Decimal(r.data["total"])), (None, 6000))

    def test_bad_code_creates_no_order(self):
        self.assertEqual(self.buy("NOPE").status_code, 404)
        self.assertEqual(Order.objects.count(), 0)

    def test_conditions(self):
        for field, value, code in [
            ("is_active", False, 404), ("valid_until", timezone.now() - timedelta(days=1), 400),
            ("min_order_total", 6000, 400), ("max_uses", 0, 409),
        ]:
            promo = PromoCode.objects.create(code=f"X{field}", discount_percent=10, **{field: value})
            self.assertEqual(self.buy(promo.code).status_code, code, field)

    def test_one_use_per_customer_and_cancel_frees_it(self):
        self.buy("BOOK10")
        self.assertEqual(self.buy("BOOK10").status_code, 409)
        self.assertEqual(self.buy("BOOK10", email="other@test.kz").status_code, 201)
        Order.objects.filter(customer__email="buyer@test.kz").update(status="cancelled")
        self.assertEqual(self.buy("BOOK10").status_code, 201)

    def test_max_uses(self):
        PromoCode.objects.filter(pk=self.promo.pk).update(max_uses=1)
        self.assertEqual(self.buy("BOOK10").status_code, 201)
        self.assertEqual(self.buy("BOOK10", email="other@test.kz").status_code, 409)

    def test_check_endpoint(self):
        body = {"code": "book10", "items": [{"product_id": "P-9001", "quantity": 2}]}
        r = self.client.post("/api/promo/check/", body, format="json")
        self.assertEqual((r.status_code, r.data["discount_amount"]), (200, 1000))
        r = self.client.post("/api/promo/check/", {**body, "code": "NOPE"}, format="json")
        self.assertEqual(r.status_code, 404)


class StaffTests(APITestCase):
    def setUp(self):
        cache.clear()
        make_product(product_id="P-9001", product_name="Book", author="A", price=5000, stock_quantity=5)
        for role in ["manager", "warehouse", "finance", "support"]:
            user = User.objects.create_user(f"Staff_{role}", f"{role}@shop.kz", "Secret123!")
            Employee.objects.create(user=user, role=role)
        User.objects.create_superuser("admin", "admin@shop.kz", "Secret123!")
        User.objects.create_user("buyer@test.kz", "buyer@test.kz", "Secret123!")
        body = order_body()
        self.order = create_order(body["customer"], body["items"], address_data=ADDRESS)
        pay_order(self.order.pk, CARD)

    def login(self, name):
        r = self.client.post("/api/login/", {"email": name, "password": "Secret123!"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['token']}")
        return r.data

    def move(self, to):
        return self.client.post(f"/api/staff/orders/{self.order.pk}/delivery/", {"status": to}, format="json")

    def test_login_returns_role(self):
        self.assertEqual(self.login("manager@shop.kz")["role"], "manager")  # по почте
        self.assertEqual(self.login("Staff_manager")["role"], "manager")  # по логину
        self.assertIsNone(self.login("Buyer@test.kz")["role"])

    def test_each_role_sees_its_sections(self):
        self.assertEqual(self.client.get("/api/staff/dashboard/").status_code, 401)
        self.login("buyer@test.kz")
        self.assertEqual(self.client.get("/api/staff/dashboard/").status_code, 403)
        for name, sections in {
            "manager@shop.kz": {"sales", "delivery", "stock", "tickets"},
            "admin": {"sales", "delivery", "stock", "tickets"},
            "warehouse@shop.kz": {"stock"}, "finance@shop.kz": {"sales"},
            "support@shop.kz": {"delivery", "tickets"},
        }.items():
            self.login(name)
            data = self.client.get("/api/staff/dashboard/").data
            self.assertEqual(set(data) - {"role", "month"}, sections, name)

    def test_dashboard_numbers(self):
        self.login("manager@shop.kz")
        data = self.client.get("/api/staff/dashboard/").data
        self.assertEqual(
            data["sales"]["summary"], {"revenue": 6000, "orders": 1, "books_sold": 1, "average_order": 6000}
        )
        self.assertEqual(data["sales"]["by_month"][-1]["revenue"], 6000)
        self.assertEqual(data["sales"]["best_sellers"][0]["copies_sold"], 1)
        self.assertEqual(data["sales"]["categories"][0]["revenue"], 5000)
        self.assertEqual(data["delivery"], {"processing": 1, "packed": 0, "shipped": 0, "delivered": 0})
        self.assertEqual(data["stock"]["low"][0]["stock_quantity"], 4)
        self.assertEqual(self.client.get("/api/staff/dashboard/?month=12-2026").status_code, 400)

    def test_delivery_goes_step_by_step(self):
        self.login("support@shop.kz")
        self.assertEqual(self.move("delivered").status_code, 409)  # шаги пропускать нельзя
        for step in ["packed", "shipped", "delivered"]:
            self.assertEqual(self.move(step).status_code, 200, step)
        self.assertEqual(self.move("delivered").status_code, 409)
        self.assertEqual(self.move(None).status_code, 409)  # после последнего шага идти некуда
        self.assertEqual(len(self.client.get("/api/staff/orders/?status=delivered").data), 1)

        # Покупатель видит статус и историю, но не имя сотрудника
        data = self.client.get(f"/api/orders/{self.order.public_code}/").data
        self.assertEqual(data["delivery_status"], "delivered")
        steps = [event["status"] for event in data["delivery_events"]]
        self.assertEqual(steps, ["processing", "packed", "shipped", "delivered"])
        self.assertEqual(set(data["delivery_events"][0]), {"status", "changed_at"})

    def test_who_can_change_delivery(self):
        self.assertEqual(self.move("packed").status_code, 401)
        for name in ["buyer@test.kz", "warehouse@shop.kz", "finance@shop.kz"]:
            self.login(name)
            self.assertEqual(self.move("packed").status_code, 403, name)
            self.assertEqual(self.client.get("/api/staff/orders/").status_code, 403, name)

    def test_unpaid_order_has_no_delivery(self):
        Order.objects.filter(pk=self.order.pk).update(status="cancelled")
        self.login("manager@shop.kz")
        self.assertEqual(self.move("packed").status_code, 409)
        self.assertIsNone(self.client.get(f"/api/orders/{self.order.public_code}/").data["delivery_status"])
