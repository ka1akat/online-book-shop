"""Отчёты для сотрудников: кто видит, кто нет, и что в них считается."""

import base64

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import Category, Customer, Employee, Order, OrderItem, Payment, Product, StockRequest
from .test_helpers import make_address


def basic(username):
    # Так же, как Postman: Authorization: Basic <логин:пароль>
    return {"HTTP_AUTHORIZATION": "Basic " + base64.b64encode(f"{username}:Secret123!".encode()).decode()}


class ReportAccessTests(APITestCase):
    def setUp(self):
        for role in ["manager", "warehouse", "finance"]:
            user = User.objects.create_user(role, password="Secret123!")
            Employee.objects.create(user=user, role=role)
        # Админ (суперпользователь из createsuperuser) видит все отчёты, без роли в EMPLOYEES
        User.objects.create_superuser("admin", "admin@bookshop.kz", "Secret123!")

        novels = Category.objects.create(category_name="Novels")
        self.book = Product.objects.create(
            product_id="P-9001", product_name="Report Book", author="A", category=novels, price=5000, stock_quantity=0,
        )
        customer = Customer.objects.create(full_name="Buyer", email="buyer@example.com")
        StockRequest.objects.create(customer=customer, product=self.book)

        from django.utils import timezone
        order = Order.objects.create(customer=customer, address=make_address(customer), status="paid", reserved_until=timezone.now())
        OrderItem.objects.create(order=order, product=self.book, quantity=2, unit_price=5000)
        Payment.objects.create(order=order, transaction_id="TX-REPORT1", amount=10000, status="success")
        self.month = timezone.localdate().strftime("%Y-%m")

    def test_monthly_sales_only_for_manager(self):
        url = f"/api/reports/monthly-sales/?month={self.month}"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url, **basic("warehouse")).status_code, 403)
        self.assertEqual(self.client.get(url, **basic("finance")).status_code, 403)

        for role in ["manager", "admin"]:
            response = self.client.get(url, **basic(role))
            self.assertEqual(response.status_code, 200, role)
            [row] = response.data["categories"]
            self.assertEqual((row["category_name"], row["units_sold"]), ("Novels", 2))
            self.assertEqual(int(row["revenue"]), 10000)

    def test_demand_report_for_warehouse_and_manager(self):
        url = "/api/reports/demand/"
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url, **basic("finance")).status_code, 403)

        for role in ["warehouse", "manager", "admin"]:
            response = self.client.get(url, **basic(role))
            self.assertEqual(response.status_code, 200, role)
            self.assertEqual(response.data[0]["product_id"], "P-9001")
            self.assertEqual(response.data[0]["request_count"], 1)

    def test_bad_month_format(self):
        response = self.client.get("/api/reports/monthly-sales/?month=11-2026", **basic("manager"))
        self.assertEqual(response.status_code, 400)
