"""Тесты: фото покупателя в личном кабинете (GET / PUT / DELETE /api/account/avatar/)."""

from rest_framework.test import APITestCase

from .models import Customer

PHOTO = "data:image/jpeg;base64," + "A" * 1000


class AvatarTests(APITestCase):
    def register(self, email="karakat@example.com"):
        r = self.client.post("/api/register/", {
            "full_name": "Karakat", "email": email, "password": "StrongPass-2026"}, format="json")
        self.assertEqual(r.status_code, 201, r.data)
        return {"HTTP_AUTHORIZATION": f"Bearer {r.data['token']}"}

    def test_guest_cannot_use_avatar(self):
        self.assertEqual(self.client.get("/api/account/avatar/").status_code, 401)
        self.assertEqual(self.client.put("/api/account/avatar/", {"avatar": PHOTO}, format="json").status_code, 401)

    def test_no_photo_by_default(self):
        r = self.client.get("/api/account/avatar/", **self.register())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["avatar"], "")

    def test_upload_and_remove_photo(self):
        auth = self.register()
        r = self.client.put("/api/account/avatar/", {"avatar": PHOTO}, format="json", **auth)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Customer.objects.get(email="karakat@example.com").avatar, PHOTO)
        self.assertEqual(self.client.get("/api/account/avatar/", **auth).data["avatar"], PHOTO)

        r = self.client.delete("/api/account/avatar/", **auth)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["avatar"], "")

    def test_photo_belongs_to_its_owner(self):
        self.client.put("/api/account/avatar/", {"avatar": PHOTO}, format="json", **self.register())
        other = self.register("aidana@example.com")
        self.assertEqual(self.client.get("/api/account/avatar/", **other).data["avatar"], "")

    def test_only_images_are_accepted(self):
        auth = self.register()
        for bad in ["hello", "data:text/html;base64,PHNjcmlwdD4=", "javascript:alert(1)", 123]:
            r = self.client.put("/api/account/avatar/", {"avatar": bad}, format="json", **auth)
            self.assertEqual(r.status_code, 400, bad)

    def test_too_large_photo_is_rejected(self):
        auth = self.register()
        r = self.client.put("/api/account/avatar/", {"avatar": "data:image/png;base64," + "A" * 250_000}, format="json", **auth)
        self.assertEqual(r.status_code, 400)
