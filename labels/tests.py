from django.contrib.auth.models import User
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from statuses.models import Status
from tasks.models import Task

from .models import Label


class LabelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="label_user",
            password="SecurePass2026!",
        )
        cls.status = Status.objects.create(name="Новый")

        cls.linked = Label.objects.create(name="Срочно")
        cls.free = Label.objects.create(name="Улучшение")

        cls.task = Task.objects.create(
            name="Задача с меткой",
            status=cls.status,
            author=cls.user,
        )
        cls.task.labels.add(cls.linked)

    def setUp(self):
        self.client.force_login(self.user)

    def test_list(self):
        response = self.client.get(reverse("labels"))

        self.assertEqual(response.status_code, 200)
        for value in (
            "Метки", "Срочно", "Улучшение", "Дата создания",
            "Создать метку", "Изменить", "Удалить",
        ):
            self.assertContains(response, value)

    def test_create_form(self):
        response = self.client.get(reverse("label_create"))

        self.assertContains(response, 'name="name"')
        self.assertContains(response, 'id="id_name"')
        self.assertContains(response, "Имя")
        self.assertContains(response, "Создать")

    def test_create(self):
        response = self.client.post(
            reverse("label_create"),
            {"name": "Баг"},
            follow=True,
        )

        self.assertRedirects(response, reverse("labels"))
        self.assertContains(response, "Метка успешно создана")
        self.assertTrue(Label.objects.filter(name="Баг").exists())

    def test_duplicate_name(self):
        response = self.client.post(
            reverse("label_create"),
            {"name": "Срочно"},
        )

        self.assertEqual(response.status_code, 200)

        error = response.context["form"].errors["name"][0].lower()
        self.assertTrue(
            "already exists" in error or "уже существует" in error
        )

    def test_update(self):
        url = reverse("label_update", args=[self.free.pk])

        response = self.client.post(
            url,
            {"name": "Фича"},
            follow=True,
        )

        self.assertRedirects(response, reverse("labels"))
        self.assertContains(response, "Метка успешно изменена")

        self.free.refresh_from_db()
        self.assertEqual(self.free.name, "Фича")

    def test_delete_unused_label(self):
        url = reverse("label_delete", args=[self.free.pk])

        self.assertContains(self.client.get(url), "Да, удалить")

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("labels"))
        self.assertContains(response, "Метка успешно удалена")
        self.assertFalse(Label.objects.filter(pk=self.free.pk).exists())

    def test_cannot_delete_linked_label(self):
        url = reverse("label_delete", args=[self.linked.pk])

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("labels"))
        self.assertContains(response, "Невозможно удалить метку")
        self.assertTrue(Label.objects.filter(pk=self.linked.pk).exists())

        self.assertTrue(
            self.task.labels.filter(pk=self.linked.pk).exists()
        )

    def test_model_protects_linked_label(self):
        with self.assertRaises(ProtectedError):
            self.linked.delete()

        with self.assertRaises(ProtectedError):
            Label.objects.filter(pk=self.linked.pk).delete()

        self.assertTrue(Label.objects.filter(pk=self.linked.pk).exists())

    def test_can_delete_after_unlinking(self):
        self.task.labels.remove(self.linked)

        response = self.client.post(
            reverse("label_delete", args=[self.linked.pk]),
            follow=True,
        )

        self.assertRedirects(response, reverse("labels"))
        self.assertContains(response, "Метка успешно удалена")

    def test_task_form_supports_multiple_labels(self):
        response = self.client.get(reverse("task_create"))

        self.assertContains(response, 'name="labels"')
        self.assertContains(response, 'id="id_labels"')
        self.assertContains(response, "multiple")

    def test_create_task_with_two_labels(self):
        response = self.client.post(
            reverse("task_create"),
            {
                "name": "Вторая задача с метками",
                "description": "Проверка нескольких меток",
                "status": self.status.pk,
                "labels": [self.linked.pk, self.free.pk],
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("tasks"))

        task = Task.objects.get(name="Вторая задача с метками")

        self.assertEqual(task.labels.count(), 2)
        self.assertIn(self.linked, task.labels.all())
        self.assertIn(self.free, task.labels.all())

    def test_update_task_labels(self):
        response = self.client.post(
            reverse("task_update", args=[self.task.pk]),
            {
                "name": self.task.name,
                "description": self.task.description,
                "status": self.status.pk,
                "executor": "",
                "labels": [self.free.pk],
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("tasks"))

        self.task.refresh_from_db()
        self.assertEqual(
            list(self.task.labels.values_list("pk", flat=True)),
            [self.free.pk],
        )

    def test_guest_requires_login(self):
        self.client.logout()

        urls = [
            reverse("labels"),
            reverse("label_create"),
            reverse("label_update", args=[self.free.pk]),
            reverse("label_delete", args=[self.free.pk]),
        ]

        for url in urls:
            response = self.client.get(url)

            self.assertRedirects(
                response,
                f'{reverse("login")}?next={url}',
                fetch_redirect_response=False,
            )

    def test_guest_cannot_modify_labels(self):
        self.client.logout()

        requests = [
            (reverse("label_create"), {"name": "Чужая метка"}),
            (
                reverse("label_update", args=[self.free.pk]),
                {"name": "Подмена"},
            ),
            (reverse("label_delete", args=[self.free.pk]), {}),
        ]

        for url, data in requests:
            response = self.client.post(url, data)

            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("login")))

        self.free.refresh_from_db()
        self.assertEqual(self.free.name, "Улучшение")
        self.assertEqual(Label.objects.count(), 2)