from unittest.mock import patch

from django.contrib.auth.models import User
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Status


class StatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="status_user",
            password="SecurePass2026!",
        )
        cls.status = Status.objects.create(name="Новый")

    def setUp(self):
        self.client.force_login(self.user)

    def test_list(self):
        response = self.client.get(reverse("statuses"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Новый")
        self.assertContains(response, "Дата создания")
        self.assertContains(response, "Создать статус")
        self.assertContains(response, "Изменить")
        self.assertContains(response, "Удалить")

    def test_create_form(self):
        response = self.client.get(reverse("status_create"))

        self.assertContains(response, 'name="name"')
        self.assertContains(response, 'id="id_name"')
        self.assertContains(response, "Имя")
        self.assertContains(response, "Создать")

    def test_create(self):
        response = self.client.post(
            reverse("status_create"),
            {"name": "В работе"},
            follow=True,
        )

        self.assertRedirects(response, reverse("statuses"))
        self.assertTrue(
            Status.objects.filter(name="В работе").exists()
        )
        self.assertContains(response, "Статус успешно создан")

    def test_duplicate_name(self):
        response = self.client.post(
            reverse("status_create"),
            {"name": "Новый"},
        )

        self.assertEqual(response.status_code, 200)
        errors = response.context["form"].errors["name"][0].lower()

        self.assertTrue(
            "already exists" in errors or "уже существует" in errors
        )

    def test_update(self):
        url = reverse("status_update", args=[self.status.pk])

        response = self.client.post(
            url,
            {"name": "На тестировании"},
            follow=True,
        )

        self.assertRedirects(response, reverse("statuses"))
        self.assertContains(response, "Статус успешно изменен")
        self.status.refresh_from_db()
        self.assertEqual(self.status.name, "На тестировании")

    def test_delete(self):
        url = reverse("status_delete", args=[self.status.pk])

        self.assertContains(self.client.get(url), "Да, удалить")

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("statuses"))
        self.assertContains(response, "Статус успешно удален")
        self.assertFalse(
            Status.objects.filter(pk=self.status.pk).exists()
        )

    def test_protected_delete(self):
        url = reverse("status_delete", args=[self.status.pk])

        with patch.object(
            Status,
            "delete",
            side_effect=ProtectedError(
                "Status is protected", [self.status]
            ),
        ):
            response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("statuses"))
        self.assertContains(response, "Невозможно удалить статус")
        self.assertTrue(
            Status.objects.filter(pk=self.status.pk).exists()
        )

    def test_guest_requires_login(self):
        self.client.logout()

        urls = [
            reverse("statuses"),
            reverse("status_create"),
            reverse("status_update", args=[self.status.pk]),
            reverse("status_delete", args=[self.status.pk]),
        ]

        for url in urls:
            response = self.client.get(url)

            self.assertRedirects(
                response,
                f'{reverse("login")}?next={url}',
                fetch_redirect_response=False,
            )

    def test_guest_cannot_change_status(self):
        self.client.logout()

        requests = [
            (reverse("status_create"), {"name": "Новый статус"}),
            (
                reverse("status_update", args=[self.status.pk]),
                {"name": "Измененный"},
            ),
            (reverse("status_delete", args=[self.status.pk]), {}),
        ]

        for url, data in requests:
            response = self.client.post(url, data)

            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("login")))

        self.assertEqual(Status.objects.count(), 1)
        self.status.refresh_from_db()
        self.assertEqual(self.status.name, "Новый")