from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel


class Goal(OwnedModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Em andamento"
        DONE = "done", "Alcançada"
        CANCELLED = "cancelled", "Cancelada"

    title = models.CharField("objetivo", max_length=160)
    description = models.TextField("descrição", blank=True)
    due_date = models.DateField("prazo", null=True, blank=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.ACTIVE)
    target_value = models.DecimalField("valor alvo", max_digits=12, decimal_places=2, null=True, blank=True,
                                       help_text="Opcional. Sem alvo, o progresso vem dos projetos e tarefas vinculados.")
    current_value = models.DecimalField("valor atual", max_digits=12, decimal_places=2, default=0)
    unit = models.CharField("unidade", max_length=20, blank=True)
    projects = models.ManyToManyField("projects.Project", verbose_name="workspaces", blank=True, related_name="goals")
    tasks = models.ManyToManyField("tasks.Task", verbose_name="tarefas", blank=True, related_name="goals")

    class Meta:
        ordering = ["due_date", "-created_at"]
        verbose_name = "meta"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("goals:detail", args=[self.pk])

    @property
    def progress(self):
        if self.status == self.Status.DONE:
            return 100
        if self.target_value:
            return max(0, min(100, round(self.current_value * 100 / self.target_value)))
        parts = [p.progress for p in self.projects.all()]
        tasks = list(self.tasks.all())
        parts += [100 if t.status == "done" else 0 for t in tasks]
        return round(sum(parts) / len(parts)) if parts else 0
