from django.contrib.auth.models import User
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse

from labels.models import Label
from statuses.models import Status

from .models import Task


class TaskTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username="task_author", password="SecurePass2026!"
        )
        cls.executor = User.objects.create_user(
            username="task_executor", password="SecurePass2026!"
        )
        cls.status = Status.objects.create(name="Новый")
        cls.label = Label.objects.create(name="Срочно")

        cls.task = Task.objects.create(
            name="Первая задача",
            description="Описание первой задачи",
            status=cls.status,
            author=cls.author,
            executor=cls.executor,
        )
        cls.task.labels.add(cls.label)

    def setUp(self):
        self.client.force_login(self.author)

    def test_list(self):
        response = self.client.get(reverse("tasks"))
        self.assertEqual(response.status_code, 200)

        for value in (
            "Первая задача", "Новый", "task_author",
            "task_executor", "Создать задачу", "Показать",
            "Изменить", "Удалить", "Дата создания",
        ):
            self.assertContains(response, value)

    def test_create_form(self):
        response = self.client.get(reverse("task_create"))

        for field in (
            "name", "description", "status", "executor", "labels"
        ):
            self.assertContains(response, f'name="{field}"')
            self.assertContains(response, f'id="id_{field}"')

        for label in (
            "Имя", "Описание", "Статус", "Исполнитель", "Метки"
        ):
            self.assertContains(response, label)

    def test_create_and_author(self):
        response = self.client.post(reverse("task_create"), {
            "name": "Вторая задача",
            "description": "Проверяем создание",
            "status": self.status.pk,
            "executor": self.executor.pk,
            "labels": [self.label.pk],
        }, follow=True)

        self.assertRedirects(response, reverse("tasks"))
        self.assertContains(response, "Задача успешно создана")

        task = Task.objects.get(name="Вторая задача")
        self.assertEqual(task.author, self.author)
        self.assertEqual(task.executor, self.executor)
        self.assertEqual(task.status, self.status)
        self.assertIn(self.label, task.labels.all())

    def test_create_without_executor_or_labels(self):
        response = self.client.post(reverse("task_create"), {
            "name": "Без исполнителя",
            "description": "",
            "status": self.status.pk,
        }, follow=True)

        self.assertRedirects(response, reverse("tasks"))
        task = Task.objects.get(name="Без исполнителя")
        self.assertIsNone(task.executor)
        self.assertEqual(task.labels.count(), 0)

    def test_unique_name(self):
        response = self.client.post(reverse("task_create"), {
            "name": "Первая задача",
            "status": self.status.pk,
        })

        self.assertEqual(response.status_code, 200)
        error = response.context["form"].errors["name"][0].lower()
        self.assertTrue(
            "already exists" in error or "уже существует" in error
        )

    def test_detail(self):
        response = self.client.get(
            reverse("task_detail", args=[self.task.pk])
        )

        for value in (
            "Первая задача",
            "Описание первой задачи",
            "Новый",
            "task_author",
            "task_executor",
            "Срочно",
            "Метки",
            "Дата создания",
        ):
            self.assertContains(response, value)

    def test_update_by_another_authenticated_user(self):
        self.client.force_login(self.executor)

        response = self.client.post(
            reverse("task_update", args=[self.task.pk]),
            {
                "name": "Обновленная задача",
                "description": "Новое описание",
                "status": self.status.pk,
                "executor": "",
                "labels": [],
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("tasks"))
        self.assertContains(response, "Задача успешно изменена")
        self.task.refresh_from_db()
        self.assertEqual(self.task.name, "Обновленная задача")
        self.assertEqual(self.task.author, self.author)
        self.assertIsNone(self.task.executor)

    def test_only_author_can_delete(self):
        url = reverse("task_delete", args=[self.task.pk])

        self.client.force_login(self.executor)
        for response in (
            self.client.get(url, follow=True),
            self.client.post(url, follow=True),
        ):
            self.assertRedirects(response, reverse("tasks"))
            self.assertContains(
                response, "Задачу может удалить только ее автор"
            )

        self.assertTrue(
            Task.objects.filter(pk=self.task.pk).exists()
        )

    def test_author_can_delete(self):
        url = reverse("task_delete", args=[self.task.pk])

        self.assertContains(self.client.get(url), "Да, удалить")

        response = self.client.post(url, follow=True)
        self.assertRedirects(response, reverse("tasks"))
        self.assertContains(response, "Задача успешно удалена")
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_guest_cannot_access_or_modify(self):
        self.client.logout()

        urls = [
            reverse("tasks"),
            reverse("task_create"),
            reverse("task_detail", args=[self.task.pk]),
            reverse("task_update", args=[self.task.pk]),
            reverse("task_delete", args=[self.task.pk]),
        ]

        for url in urls:
            response = self.client.get(url)
            self.assertRedirects(
                response,
                f'{reverse("login")}?next={url}',
                fetch_redirect_response=False,
            )

        for url, data in (
            (
                reverse("task_create"),
                {"name": "Unauthorized", "status": self.status.pk},
            ),
            (
                reverse("task_update", args=[self.task.pk]),
                {"name": "Changed", "status": self.status.pk},
            ),
            (reverse("task_delete", args=[self.task.pk]), {}),
        ):
            response = self.client.post(url, data)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith(reverse("login")))

        self.assertEqual(Task.objects.count(), 1)

    def test_cannot_delete_status_with_task(self):
        response = self.client.post(
            reverse("status_delete", args=[self.status.pk]),
            follow=True,
        )

        self.assertRedirects(response, reverse("statuses"))
        self.assertContains(response, "Невозможно удалить статус")
        self.assertTrue(
            Status.objects.filter(pk=self.status.pk).exists()
        )

    def test_cannot_delete_user_with_task(self):
        response = self.client.post(
            reverse("user_delete", args=[self.author.pk]),
            follow=True,
        )

        self.assertRedirects(response, reverse("users"))
        self.assertContains(response, "Невозможно удалить пользователя")
        self.assertTrue(
            User.objects.filter(pk=self.author.pk).exists()
        )

        self.client.force_login(self.executor)
        response = self.client.post(
            reverse("user_delete", args=[self.executor.pk]),
            follow=True,
        )

        self.assertRedirects(response, reverse("users"))
        self.assertContains(response, "Невозможно удалить пользователя")
        self.assertTrue(
            User.objects.filter(pk=self.executor.pk).exists()
        )

    def test_foreign_keys_protect_related_records(self):
        with self.assertRaises(ProtectedError):
            self.status.delete()

        with self.assertRaises(ProtectedError):
            self.author.delete()

        with self.assertRaises(ProtectedError):
            self.executor.delete()