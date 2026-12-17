from django.contrib import admin

from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "name", "status", "author", "executor", "created_at"
    )
    list_filter = ("status", "created_at")
    search_fields = ("name", "description")
    filter_horizontal = ("labels",)