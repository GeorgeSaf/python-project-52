from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import RegistrationForm, SignInForm, UserUpdateForm


class UsersListView(ListView):
    model = User
    template_name = "users/list.html"
    context_object_name = "users"
    ordering = "pk"


class FormPageMixin:
    template_name = "users/form.html"
    page_title = ""
    submit_label = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.page_title
        context["submit_label"] = self.submit_label
        return context


class RegistrationView(FormPageMixin, CreateView):
    model = User
    form_class = RegistrationForm
    page_title = "Регистрация"
    submit_label = "Зарегистрировать"
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request, "Пользователь успешно зарегистрирован"
        )
        return response


class OwnerOnlyMixin(UserPassesTestMixin):
    def test_func(self):
        return (
            self.request.user.is_authenticated
            and self.get_object().pk == self.request.user.pk
        )

    def handle_no_permission(self):
        messages.error(self.request, "У вас нет прав для изменения")
        return redirect("users")


class UserUpdateView(OwnerOnlyMixin, FormPageMixin, UpdateView):
    model = User
    form_class = UserUpdateForm
    page_title = "Изменение пользователя"
    submit_label = "Изменить"
    success_url = reverse_lazy("users")

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.cleaned_data.get("password2"):
            update_session_auth_hash(self.request, self.object)
        messages.success(self.request, "Пользователь успешно изменен")
        return response


class UserDeleteView(OwnerOnlyMixin, DeleteView):
    model = User
    template_name = "users/confirm_delete.html"
    success_url = reverse_lazy("users")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request,
                "Невозможно удалить пользователя",
            )
            return redirect("users")
        auth_logout(self.request)
        messages.success(self.request, "Пользователь успешно удален")
        return response


class SignInView(FormPageMixin, LoginView):
    template_name = "users/form.html"
    authentication_form = SignInForm
    page_title = "Вход"
    submit_label = "Войти"
    next_page = reverse_lazy("index")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Вы залогинены")
        return response


class SignOutView(LogoutView):
    next_page = reverse_lazy("index")

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.success(request, "Вы разлогинены")
        return response