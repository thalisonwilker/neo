from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel


class Meeting(OwnedModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Agendada"
        DONE = "done", "Realizada"
        CANCELED = "canceled", "Cancelada"

    workspace = models.ForeignKey("projects.Project", verbose_name="workspace", on_delete=models.CASCADE,
                                  related_name="meetings")
    work_project = models.ForeignKey("workprojects.WorkProject", verbose_name="projeto", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="meetings")
    title = models.CharField("título", max_length=200)
    starts_at = models.DateTimeField("início")
    ends_at = models.DateTimeField("fim", null=True, blank=True)
    location = models.CharField("local ou link", max_length=300, blank=True)
    participants = models.TextField("participantes", blank=True, help_text="Um por linha.")
    agenda = models.TextField("pauta", blank=True)
    minutes = models.TextField("ata", blank=True)
    decisions = models.TextField("decisões", blank=True)
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.SCHEDULED)
    archived = models.BooleanField("arquivada", default=False)

    class Meta:
        ordering = ["-starts_at"]
        verbose_name = "reunião"
        verbose_name_plural = "reuniões"
        indexes = [models.Index(fields=["workspace", "starts_at"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("meetings:detail", args=[self.workspace_id, self.pk])

    @property
    def participant_list(self):
        return [p.strip() for p in self.participants.splitlines() if p.strip()]
