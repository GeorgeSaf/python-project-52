from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models.deletion import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Label


class LabelLoginRequiredMixin(LoginRequiredMixin):
    login_url = reverse_lazy("login")


class LabelListView(LabelLoginRequiredMixin, ListView):
    model = Label
    template_name = "labels/list.html"
    context_object_name = "labels"


class LabelFormMixin:
    template_name = "labels/form.html"
    page_title = ""
    submit_label = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.page_title
        context["submit_label"] = self.submit_label
        return context

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields["name"].widget.attrs["class"] = (
            "block w-full rounded-lg border border-slate-300 "
            "bg-white px-3 py-2 text-sm"
        )
        return form


class LabelCreateView(LabelLoginRequiredMixin, LabelFormMixin, CreateView):
    model = Label
    fields = ("name",)
    page_title = "Создать метку"
    submit_label = "Создать"
    success_url = reverse_lazy("labels")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Метка успешно создана")
        return response


class LabelUpdateView(LabelLoginRequiredMixin, LabelFormMixin, UpdateView):
    model = Label
    fields = ("name",)
    page_title = "Изменение метки"
    submit_label = "Изменить"
    success_url = reverse_lazy("labels")

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Метка успешно изменена")
        return response


class LabelDeleteView(LabelLoginRequiredMixin, DeleteView):
    model = Label
    template_name = "labels/confirm_delete.html"
    success_url = reverse_lazy("labels")

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, "Невозможно удалить метку")
            return redirect("labels")

        messages.success(self.request, "Метка успешно удалена")
        return response