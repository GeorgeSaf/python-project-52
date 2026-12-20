from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    UpdateView,
)
from django_filters.views import FilterView

from .filters import TaskFilter, executor_label
from .models import Task


class TaskLoginRequiredMixin(LoginRequiredMixin):
    login_url = reverse_lazy("login")


class TaskListView(TaskLoginRequiredMixin, FilterView):
    model = Task
    template_name = "tasks/list.html"
    context_object_name = "tasks"
    filterset_class = TaskFilter

    def get_queryset(self):
        return (
            Task.objects
            .select_related("status", "author", "executor")
            .prefetch_related("labels")
        )


class TaskDetailView(TaskLoginRequiredMixin, DetailView):
    model = Task
    template_name = "tasks/detail.html"
    context_object_name = "task"

    def get_queryset(self):
        return (
            Task.objects
            .select_related("status", "author", "executor")
            .prefetch_related("labels")
        )


class TaskFormMixin:
    template_name = "tasks/form.html"
    fields = ("name", "description", "status", "executor", "labels")
    page_title = ""
    submit_label = ""

    def get_form(self, form_class=None):
        form = super().get_form(form_class)

        for field in form.fields.values():
            field.widget.attrs["class"] = (
                "block w-full rounded-lg border border-slate-300 "
                "bg-white px-3 py-2 text-sm"
            )

        form.fields["executor"].label_from_instance = executor_label
        form.fields["labels"].widget.attrs["size"] = 6
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.page_title
        context["submit_label"] = self.submit_label
        return context


class TaskCreateView(
    TaskLoginRequiredMixin, TaskFormMixin, CreateView
):
    model = Task
    page_title = "Создать задачу"
    submit_label = "Создать"
    success_url = reverse_lazy("tasks")

    def form_valid(self, form):
        form.instance.author = self.request.user
        response = super().form_valid(form)
        messages.success(self.request, "Задача успешно создана")
        return response


class TaskUpdateView(
    TaskLoginRequiredMixin, TaskFormMixin, UpdateView
):
    model = Task
    page_title = "Изменение задачи"
    submit_label = "Изменить"
    success_url = reverse_lazy("tasks")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Задача успешно изменена")
        return response


class TaskDeleteView(
    TaskLoginRequiredMixin, UserPassesTestMixin, DeleteView
):
    model = Task
    template_name = "tasks/confirm_delete.html"
    success_url = reverse_lazy("tasks")

    def test_func(self):
        return self.get_object().author_id == self.request.user.pk

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()

        messages.error(
            self.request,
            "Задачу может удалить только ее автор",
        )
        return redirect("tasks")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Задача успешно удалена")
        return response