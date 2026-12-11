from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel, Tag


class Note(OwnedModel):
    title = models.CharField("título", max_length=200)
    body = models.TextField("conteúdo (Markdown)", blank=True)
    favorite = models.BooleanField("favorita", default=False)
    project = models.ForeignKey("projects.Project", verbose_name="workspace", null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="notes")
    task = models.ForeignKey("tasks.Task", verbose_name="tarefa", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="notes")
    epic = models.ForeignKey("epics.Epic", verbose_name="épico", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="notes")
    tags = models.ManyToManyField(Tag, blank=True, related_name="notes")

    class Meta:
        ordering = ["-favorite", "-updated_at"]
        verbose_name = "anotação"
        verbose_name_plural = "anotações"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("notes:detail", args=[self.pk])
