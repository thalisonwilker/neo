from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel
from apps.workprojects.links import work_project_field


class Event(OwnedModel):
    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", blank=True)
    start = models.DateTimeField("início")
    end = models.DateTimeField("fim", null=True, blank=True)
    all_day = models.BooleanField("dia inteiro", default=False)
    project = models.ForeignKey("projects.Project", verbose_name="workspace", null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="events")
    work_project = work_project_field("events")

    notes = models.ManyToManyField("notes.Note", verbose_name="anotações", blank=True, related_name="events")

    class Meta:
        ordering = ["start"]
        verbose_name = "evento"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.work_project_id and not self.project_id:
            self.project_id = self.work_project.workspace_id
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("calendar:update", args=[self.pk])
