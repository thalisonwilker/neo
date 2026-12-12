from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel, Tag
from apps.workprojects.links import work_project_field


class Note(OwnedModel):
    title = models.CharField("título", max_length=200)
    body = models.TextField("conteúdo (Markdown)", blank=True)
    favorite = models.BooleanField("favorita", default=False)
    project = models.ForeignKey("projects.Project", verbose_name="workspace", null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="notes")
    work_project = work_project_field("notes")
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

    def save(self, *args, **kwargs):
        if not self.work_project_id:
            parent = (self.task if self.task_id else None) or (self.epic if self.epic_id else None)
            self.work_project_id = parent.work_project_id if parent else None
        if self.work_project_id and not self.project_id:
            self.project_id = self.work_project.workspace_id
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("notes:detail", args=[self.pk])
