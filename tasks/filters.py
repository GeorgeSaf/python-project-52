import django_filters
from django import forms
from django.contrib.auth import get_user_model

from labels.models import Label
from statuses.models import Status

from .models import Task

SELECT_STYLE = (
    "block w-full rounded-lg border border-slate-300 "
    "bg-white px-3 py-2 text-sm text-slate-900"
)


def executor_label(user):
    return user.get_full_name() or user.get_username()


class TaskFilter(django_filters.FilterSet):
    status = django_filters.ModelChoiceFilter(
        queryset=Status.objects.all(),
        label="Статус",
        widget=forms.Select(attrs={"class": SELECT_STYLE}),
    )

    executor = django_filters.ModelChoiceFilter(
        queryset=get_user_model().objects.all(),
        label="Исполнитель",
        widget=forms.Select(attrs={"class": SELECT_STYLE}),
    )

    labels = django_filters.ModelChoiceFilter(
        queryset=Label.objects.all(),
        label="Метка",
        distinct=True,
        widget=forms.Select(attrs={"class": SELECT_STYLE}),
    )

    self_tasks = django_filters.BooleanFilter(
        label="Только свои задачи",
        method="filter_self_tasks",
        widget=forms.CheckboxInput(
            attrs={
                "class": (
                    "h-4 w-4 rounded border-slate-300 "
                    "text-blue-600"
                )
            }
        ),
    )

    class Meta:
        model = Task
        fields = ("status", "executor", "labels", "self_tasks")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.filters["executor"].field.label_from_instance = executor_label

    def filter_self_tasks(self, queryset, name, value):
        if not value:
            return queryset

        if self.request is None or not self.request.user.is_authenticated:
            return queryset.none()

        return queryset.filter(author=self.request.user)