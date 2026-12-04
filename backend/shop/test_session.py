"""Тесты: проверка, что токен из браузера ещё действует (GET /api/session/)."""

from django.contrib.auth.models import User
from django.core import signing
from rest_framework.test import APITestCase

from .views import TOKEN_SALT


class SessionTests(APITestCase):
    def register(self):
        r = self.client.post("/api/register/", {
            "full_name": "Karakat", "email": "karakat@example.com", "password": "StrongPass-2026"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return r.data["token"]

    def test_valid_token(self):
        token = self.register()
        r = self.client.get("/api/session/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["email"], "karakat@example.com")

    def test_no_token(self):
        self.assertEqual(self.client.get("/api/session/").status_code, 401)

    def test_token_without_password_fingerprint_is_rejected(self):
        # Так выглядели токены до того, как в них добавили отпечаток пароля
        self.register()
        user = User.objects.get(email="karakat@example.com")
        old = signing.dumps({"user_id": user.id}, salt=TOKEN_SALT)
        self.assertEqual(self.client.get("/api/session/", HTTP_AUTHORIZATION=f"Bearer {old}").status_code, 401)

    def test_token_after_password_change_is_rejected(self):
        token = self.register()
        user = User.objects.get(email="karakat@example.com")
        user.set_password("AnotherPass-2026"); user.save()
        self.assertEqual(self.client.get("/api/session/", HTTP_AUTHORIZATION=f"Bearer {token}").status_code, 401)
