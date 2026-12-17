from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models.deletion import ProtectedError, RestrictedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Status


class StatusLoginRequiredMixin(LoginRequiredMixin):
    login_url = reverse_lazy("login")


class StatusListView(StatusLoginRequiredMixin, ListView):
    model = Status
    template_name = "statuses/list.html"
    context_object_name = "statuses"


class StatusFormMixin:
    template_name = "statuses/form.html"
    page_title = ""
    submit_label = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.page_title
        context["submit_label"] = self.submit_label
        return context


class StatusCreateView(
    StatusLoginRequiredMixin, StatusFormMixin, CreateView
):
    model = Status
    fields = ("name",)
    page_title = "Создать статус"
    submit_label = "Создать"
    success_url = reverse_lazy("statuses")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Статус успешно создан")
        return response


class StatusUpdateView(
    StatusLoginRequiredMixin, StatusFormMixin, UpdateView
):
    model = Status
    fields = ("name",)
    page_title = "Изменение статуса"
    submit_label = "Изменить"
    success_url = reverse_lazy("statuses")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Статус успешно изменен")
        return response


class StatusDeleteView(StatusLoginRequiredMixin, DeleteView):
    model = Status
    template_name = "statuses/confirm_delete.html"
    success_url = reverse_lazy("statuses")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except (ProtectedError, RestrictedError):
            messages.error(self.request, "Невозможно удалить статус")
            return redirect("statuses")

        messages.success(self.request, "Статус успешно удален")
        return response