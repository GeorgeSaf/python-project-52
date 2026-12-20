from django.contrib.auth.models import User
from django.test import TestCase


class UserPasswordUpdateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="original_user",
            password="Original!12345",
        )

    def setUp(self):
        self.client.force_login(self.user)
        self.url = f"/users/{self.user.pk}/update/"

    def payload(self, **overrides):
        data = {
            "first_name": "Updated",
            "last_name": "User",
            "username": "updated_user",
        }
        data.update(overrides)
        return data

    def test_update_without_password_preserves_password(self):
        old_hash = self.user.password
        response = self.client.post(self.url, self.payload())

        self.assertRedirects(response, "/users/")
        self.user.refresh_from_db()
        self.assertEqual(self.user.password, old_hash)

    def test_change_password_keeps_session(self):
        password = "N3wSecure!7294"
        response = self.client.post(
            self.url,
            self.payload(password1=password, password2=password),
            follow=True,
        )

        self.assertRedirects(response, "/users/")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(password))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_reject_mismatched_passwords(self):
        response = self.client.post(
            self.url,
            self.payload(
                password1="Secure!12345",
                password2="Different!12345",
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Original!12345"))

    def test_reject_weak_password(self):
        response = self.client.post(
            self.url,
            self.payload(password1="123", password2="123"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)
