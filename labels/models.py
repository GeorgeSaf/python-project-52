from django.db import models
from django.db.models.deletion import ProtectedError


class LabelQuerySet(models.QuerySet):
    def delete(self):
        linked = list(self.filter(tasks__isnull=False).distinct())
        if linked:
            raise ProtectedError(
                "Cannot delete labels linked to tasks", linked
            )
        return super().delete()


class Label(models.Model):
    objects = LabelQuerySet.as_manager()
    name = models.CharField("Имя", max_length=255, unique=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    def delete(self, *args, **kwargs):
        if self.tasks.exists():
            raise ProtectedError(
                "Cannot delete label linked to tasks", [self]
            )
        return super().delete(*args, **kwargs)

    class Meta:
        ordering = ("name",)
        verbose_name = "Метка"
        verbose_name_plural = "Метки"

    def __str__(self):
        return self.name