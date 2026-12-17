from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

PASSWORD = "SecurePass2026!"


class UserFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alex = User.objects.create_user(
            username="alex", password=PASSWORD
        )
        cls.maria = User.objects.create_user(
            username="maria", password=PASSWORD
        )

    def test_public_list(self):
        response = self.client.get(reverse("users"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "alex")
        self.assertContains(response, "maria")

    def test_registration_form(self):
        response = self.client.get(reverse("user_create"))
        for name in (
            "first_name", "last_name", "username",
            "password1", "password2",
        ):
            self.assertContains(response, f'name="{name}"')
            self.assertContains(response, f'id="id_{name}"')

    def test_registration(self):
        response = self.client.post(reverse("user_create"), {
            "first_name": "New",
            "last_name": "Person",
            "username": "newperson",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }, follow=True)

        self.assertRedirects(response, reverse("login"))
        self.assertTrue(
            User.objects.filter(username="newperson").exists()
        )
        self.assertContains(
            response, "Пользователь успешно зарегистрирован"
        )

    def test_duplicate_username(self):
        response = self.client.post(reverse("user_create"), {
            "username": "alex",
            "password1": PASSWORD,
            "password2": PASSWORD,
        })
        self.assertContains(response, "already exists")

    def test_login_and_logout(self):
        response = self.client.post(reverse("login"), {
            "username": "alex",
            "password": PASSWORD,
        }, follow=True)

        self.assertRedirects(response, reverse("index"))
        self.assertContains(response, "Вы залогинены")
        self.assertContains(response, "Выход")

        self.assertEqual(
            self.client.get(reverse("logout")).status_code, 405
        )

        response = self.client.post(reverse("logout"), follow=True)
        self.assertRedirects(response, reverse("index"))
        self.assertContains(response, "Вы разлогинены")

    def test_update_self(self):
        self.client.force_login(self.alex)

        response = self.client.post(
            reverse("user_update", args=[self.alex.pk]),
            {
                "username": "alex_new",
                "first_name": "Alex",
                "last_name": "Changed",
            },
            follow=True,
        )

        self.assertRedirects(response, reverse("users"))
        self.assertContains(response, "Пользователь успешно изменен")
        self.alex.refresh_from_db()
        self.assertEqual(self.alex.username, "alex_new")

    def test_cannot_modify_other_user(self):
        self.client.force_login(self.maria)

        update_url = reverse("user_update", args=[self.alex.pk])
        delete_url = reverse("user_delete", args=[self.alex.pk])

        for url in (update_url, delete_url):
            response = self.client.get(url, follow=True)
            self.assertRedirects(response, reverse("users"))
            self.assertContains(response, "У вас нет прав для изменения")

        response = self.client.post(update_url, {
            "username": "hacked",
            "first_name": "Wrong",
            "last_name": "Wrong",
        }, follow=True)
        self.assertRedirects(response, reverse("users"))

        response = self.client.post(delete_url, follow=True)
        self.assertRedirects(response, reverse("users"))

        self.assertTrue(
            User.objects.filter(pk=self.alex.pk, username="alex").exists()
        )

    def test_delete_self(self):
        self.client.force_login(self.alex)

        url = reverse("user_delete", args=[self.alex.pk])
        self.assertContains(self.client.get(url), "Да, удалить")

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("users"))
        self.assertFalse(User.objects.filter(pk=self.alex.pk).exists())
        self.assertContains(response, "Пользователь успешно удален")