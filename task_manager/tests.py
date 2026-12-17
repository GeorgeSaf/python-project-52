from django.test import SimpleTestCase
from django.urls import reverse


class HomePageTests(SimpleTestCase):
    def test_index(self):
        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Добро пожаловать в Менеджер задач!")


    def test_navigation_and_template(self):
        response = self.client.get("/")

        self.assertTemplateUsed(response, "index.html")
        self.assertContains(response, "Менеджер задач")
        self.assertContains(response, "Пользователи")
        self.assertContains(response, "Вход")
        self.assertContains(response, "Регистрация")
        self.assertContains(response, 'href="/users/"')
        self.assertContains(response, 'href="/login/"')
        self.assertContains(response, 'href="/users/create/"')

    def test_flash_message_markup(self):
        from django.template.loader import render_to_string

        html = render_to_string("base.html", {
            "messages": ["Test notification"]
        })

        self.assertIn('role="alert"', html)
        self.assertIn("Test notification", html)
