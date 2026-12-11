"""Projeto: entrega dentro de um Workspace (o `projects.Project` legado é o Workspace)."""
from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel


class WorkProject(OwnedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planejado"
        ACTIVE = "active", "Em andamento"
        PAUSED = "paused", "Pausado"
        DONE = "done", "Concluído"
        CANCELED = "canceled", "Cancelado"

    workspace = models.ForeignKey("projects.Project", verbose_name="workspace", on_delete=models.CASCADE,
                                  related_name="work_projects")
    name = models.CharField("nome", max_length=160)
    description = models.TextField("descrição", blank=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.ACTIVE)
    priority = models.PositiveSmallIntegerField("prioridade", choices=[(1, "Baixa"), (2, "Média"), (3, "Alta"), (4, "Urgente")], default=2)
    start_date = models.DateField("início", null=True, blank=True)
    due_date = models.DateField("prazo", null=True, blank=True)
    archived = models.BooleanField("arquivado", default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "projeto"
        verbose_name_plural = "projetos"
        constraints = [models.UniqueConstraint(fields=["workspace", "name"], name="workproject_nome_unico_no_workspace")]
        indexes = [models.Index(fields=["workspace", "status"])]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("workprojects:detail", args=[self.workspace_id, self.pk])

    @property
    def progress(self):
        qs = self.tasks.filter(parent__isnull=True).exclude(status="canceled")
        total = qs.count()
        if not total:
            return 100 if self.status == self.Status.DONE else 0
        return round(qs.filter(status="done").count() * 100 / total)

    @property
    def is_late(self):
        from django.utils import timezone
        return bool(self.due_date and self.due_date < timezone.localdate() and self.status not in ("done", "canceled"))
