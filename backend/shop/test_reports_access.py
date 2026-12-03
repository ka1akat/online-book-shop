"""DEF-04 regression test: the business reports must open for the roles in FR-16 and nobody else."""
from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from .models import Employee


class ReportAccessTests(APITestCase):
    def login_as(self, role):
        user = User.objects.create_user(f"{role}_user", f"{role}@example.com", "pass12345", is_staff=True)
        Employee.objects.create(user=user, role=role)
        self.client.login(username=f"{role}_user", password="pass12345")

    def test_manager_opens_both_reports(self):
        self.login_as("manager")
        self.assertEqual(self.client.get("/api/reports/demand/").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/monthly-sales/").status_code, 200)

    def test_warehouse_sees_demand_but_not_sales(self):
        self.login_as("warehouse")
        self.assertEqual(self.client.get("/api/reports/demand/").status_code, 200)
        self.assertEqual(self.client.get("/api/reports/monthly-sales/").status_code, 403)

    def test_finance_and_anonymous_are_rejected(self):
        self.assertIn(self.client.get("/api/reports/demand/").status_code, (401, 403))
        self.login_as("finance")
        self.assertEqual(self.client.get("/api/reports/demand/").status_code, 403)
        self.assertEqual(self.client.get("/api/reports/monthly-sales/").status_code, 403)

    def test_bad_month_is_400_not_403(self):
        self.login_as("manager")
        self.assertEqual(self.client.get("/api/reports/monthly-sales/?month=2026-13").status_code, 400)
