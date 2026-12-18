from urllib.parse import quote

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from labels.models import Label
from statuses.models import Status

from .models import Task


class TaskFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(
            username="filter_alice",
            password="SecurePass2026!",
        )
        cls.bob = User.objects.create_user(
            username="filter_bob",
            password="SecurePass2026!",
        )

        cls.new = Status.objects.create(name="Новый")
        cls.done = Status.objects.create(name="Завершен")

        cls.bug = Label.objects.create(name="Баг")
        cls.feature = Label.objects.create(name="Фича")

        cls.a_new = Task.objects.create(
            name="Alpha New",
            status=cls.new,
            author=cls.alice,
            executor=cls.bob,
        )
        cls.b_new = Task.objects.create(
            name="Beta New",
            status=cls.new,
            author=cls.bob,
            executor=cls.alice,
        )
        cls.a_done = Task.objects.create(
            name="Alpha Done",
            status=cls.done,
            author=cls.alice,
            executor=cls.bob,
        )
        cls.b_done = Task.objects.create(
            name="Beta Done",
            status=cls.done,
            author=cls.bob,
        )

        cls.a_new.labels.add(cls.bug)
        cls.b_new.labels.add(cls.feature)
        cls.a_done.labels.add(cls.bug, cls.feature)

    def setUp(self):
        self.client.force_login(self.alice)

    def assert_task_names(self, params, expected):
        response = self.client.get(reverse("tasks"), params)

        self.assertEqual(response.status_code, 200)
        actual = set(
            response.context["tasks"].values_list("name", flat=True)
        )
        self.assertEqual(actual, set(expected))
        return response

    def test_form_fields_and_labels(self):
        response = self.client.get(reverse("tasks"))

        for name in ("status", "executor", "labels", "self_tasks"):
            self.assertContains(response, f'name="{name}"')
            self.assertContains(response, f'id="id_{name}"')

        for label in (
            "Статус",
            "Исполнитель",
            "Метка",
            "Только свои задачи",
        ):
            self.assertContains(response, label)

        self.assertContains(response, 'method="get"')
        self.assertContains(response, "Сбросить")

    def test_no_filters_returns_all_tasks(self):
        self.assert_task_names(
            {},
            ("Alpha New", "Beta New", "Alpha Done", "Beta Done"),
        )

    def test_filter_by_status(self):
        self.assert_task_names(
            {"status": self.new.pk},
            ("Alpha New", "Beta New"),
        )

    def test_filter_by_executor(self):
        self.assert_task_names(
            {"executor": self.bob.pk},
            ("Alpha New", "Alpha Done"),
        )

    def test_filter_by_label(self):
        self.assert_task_names(
            {"labels": self.feature.pk},
            ("Beta New", "Alpha Done"),
        )

    def test_only_own_tasks(self):
        self.assert_task_names(
            {"self_tasks": "on"},
            ("Alpha New", "Alpha Done"),
        )

    def test_other_user_only_own_tasks(self):
        self.client.force_login(self.bob)

        self.assert_task_names(
            {"self_tasks": "on"},
            ("Beta New", "Beta Done"),
        )

    def test_combined_filters(self):
        self.assert_task_names(
            {
                "status": self.done.pk,
                "executor": self.bob.pk,
                "labels": self.bug.pk,
                "self_tasks": "on",
            },
            ("Alpha Done",),
        )

    def test_conflicting_filters_return_no_tasks(self):
        self.assert_task_names(
            {
                "status": self.new.pk,
                "executor": self.alice.pk,
                "labels": self.bug.pk,
            },
            (),
        )

    def test_selected_values_are_preserved(self):
        response = self.client.get(reverse("tasks"), {
            "status": self.new.pk,
            "labels": self.bug.pk,
            "self_tasks": "on",
        })

        form = response.context["filter"].form
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["status"], self.new)
        self.assertEqual(form.cleaned_data["labels"], self.bug)
        self.assertTrue(form.cleaned_data["self_tasks"])

    def test_unchecked_self_tasks_returns_all(self):
        self.assert_task_names(
            {"self_tasks": ""},
            ("Alpha New", "Beta New", "Alpha Done", "Beta Done"),
        )

    def test_guest_redirected_to_login(self):
        self.client.logout()

        url = reverse("tasks")
        response = self.client.get(
            url,
            {"status": self.new.pk, "self_tasks": "on"},
        )

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={quote(f"{url}?status={self.new.pk}&self_tasks=on", safe="/")}',
            fetch_redirect_response=False,
        )

    def test_filtering_does_not_modify_tasks(self):
        before = set(
            Task.objects.values_list("pk", flat=True)
        )

        self.client.get(reverse("tasks"), {
            "status": self.done.pk,
            "labels": self.bug.pk,
            "self_tasks": "on",
        })

        after = set(
            Task.objects.values_list("pk", flat=True)
        )
        self.assertEqual(before, after)