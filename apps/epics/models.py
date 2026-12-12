from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

from apps.core.models import OwnedModel, Tag
from apps.workprojects.links import work_project_field

EPIC_COLOR = "#A78BFA"  # roxo: identificação padrão dos épicos


class EpicStatus(OwnedModel):
    """Status de épico por projeto. A *categoria* guia as regras (transições, conclusão, bloqueio)."""

    class Category(models.TextChoices):
        BACKLOG = "backlog", "Backlog"
        PLANNED = "planned", "Planejado"
        DOING = "doing", "Em andamento"
        BLOCKED = "blocked", "Bloqueado"
        VALIDATION = "validation", "Em validação"
        DONE = "done", "Concluído"
        CANCELED = "canceled", "Cancelado"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="epic_statuses")
    name = models.CharField("nome", max_length=40)
    category = models.CharField("categoria", max_length=12, choices=Category.choices)
    color = models.CharField("cor", max_length=7, default="#94A3B8")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "status de épico"
        constraints = [models.UniqueConstraint(fields=["project", "name"], name="epic_status_unico_por_projeto")]

    def __str__(self):
        return self.name

    @property
    def is_done(self):
        return self.category == self.Category.DONE

    @property
    def is_closed(self):
        return self.category in (self.Category.DONE, self.Category.CANCELED)


class Epic(OwnedModel):
    class Priority(models.IntegerChoices):
        LOW = 1, "Baixa"
        MEDIUM = 2, "Média"
        HIGH = 3, "Alta"
        URGENT = 4, "Urgente"

    project = models.ForeignKey("projects.Project", verbose_name="projeto", on_delete=models.CASCADE, related_name="epics")
    work_project = work_project_field("epics")
    number = models.PositiveIntegerField("número", editable=False)
    name = models.CharField("nome", max_length=160)
    description = models.TextField("descrição (Markdown)", blank=True)
    objective = models.TextField("objetivo", blank=True)
    expected_result = models.TextField("resultado esperado", blank=True)
    assignee = models.CharField("responsável", max_length=80, blank=True)
    priority = models.PositiveSmallIntegerField("prioridade", choices=Priority.choices, default=Priority.MEDIUM)
    status = models.ForeignKey(EpicStatus, verbose_name="status", on_delete=models.PROTECT, related_name="epics")
    start_date = models.DateField("início", null=True, blank=True)
    due_date = models.DateField("prazo", null=True, blank=True)
    completed_at = models.DateTimeField("concluído em", null=True, blank=True, editable=False)
    color = models.CharField("cor", max_length=7, default=EPIC_COLOR)
    icon = models.CharField("ícone", max_length=40, default="stack-2")
    tags = models.ManyToManyField(Tag, blank=True, related_name="epics")
    estimate = models.DecimalField("estimativa de esforço", max_digits=8, decimal_places=2, null=True, blank=True)
    archived = models.BooleanField("arquivado", default=False)

    class Meta:
        ordering = ["number"]
        verbose_name = "épico"
        constraints = [models.UniqueConstraint(fields=["project", "number"], name="epico_numero_unico_por_projeto")]
        indexes = [models.Index(fields=["project", "status"]), models.Index(fields=["project", "due_date"])]

    def __str__(self):
        return f"{self.code} {self.name}"

    @property
    def code(self):
        return f"{self.project.epic_prefix}-{self.number}"

    def get_absolute_url(self):
        return reverse("epics:detail", args=[self.project_id, self.pk])

    def clean(self):
        if self.start_date and self.due_date and self.due_date < self.start_date:
            raise ValidationError({"due_date": "O prazo não pode ser anterior ao início."})
        if self.status_id and self.status.project_id != self.project_id:
            raise ValidationError({"status": "Status de outro projeto."})

    def save(self, *args, **kwargs):
        if not self.pk and not self.number:
            from apps.projects.models import Project
            with transaction.atomic():
                Project.objects.select_for_update().get(pk=self.project_id)  # serializa a numeração
                last = Epic.objects.filter(project_id=self.project_id).aggregate(m=models.Max("number"))["m"] or 0
                self.number = last + 1
                super().save(*args, **kwargs)
            return
        super().save(*args, **kwargs)


class EpicCriterion(models.Model):
    """Critério de conclusão: o épico só pode ser concluído com todos marcados."""

    epic = models.ForeignKey(Epic, on_delete=models.CASCADE, related_name="criteria")
    text = models.CharField("critério", max_length=240)
    done = models.BooleanField(default=False)
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]


class EpicDependency(models.Model):
    """`epic` depende de `other` (kind=depends) ou está relacionado a ele (kind=related)."""

    class Kind(models.TextChoices):
        DEPENDS = "depends", "Depende de"
        RELATED = "related", "Relacionado a"

    epic = models.ForeignKey(Epic, on_delete=models.CASCADE, related_name="dependencies")
    other = models.ForeignKey(Epic, on_delete=models.CASCADE, related_name="dependents")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.DEPENDS)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["epic", "other", "kind"], name="epic_dep_unica"),
            models.CheckConstraint(condition=~models.Q(epic=models.F("other")), name="epic_dep_sem_autorreferencia"),
        ]


class Milestone(OwnedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendente"
        DONE = "done", "Alcançado"

    project = models.ForeignKey("projects.Project", verbose_name="projeto", on_delete=models.CASCADE, related_name="milestones")
    work_project = work_project_field("milestones")
    epic = models.ForeignKey(Epic, verbose_name="épico", null=True, blank=True, on_delete=models.SET_NULL, related_name="milestones")
    name = models.CharField("nome", max_length=160)
    description = models.TextField("descrição", blank=True)
    due_date = models.DateField("data prevista")
    status = models.CharField("status", max_length=8, choices=Status.choices, default=Status.PENDING)
    criteria = models.TextField("critérios de conclusão", blank=True)

    class Meta:
        ordering = ["due_date", "id"]
        verbose_name = "marco"
        indexes = [models.Index(fields=["project", "due_date"])]

    def __str__(self):
        return self.name

    @property
    def is_late(self):
        return self.status == self.Status.PENDING and self.due_date < timezone.localdate()

    def save(self, *args, **kwargs):
        if self.epic_id and self.epic.work_project_id:  # o marco segue o projeto do épico
            self.work_project_id = self.epic.work_project_id
        super().save(*args, **kwargs)

    def clean(self):
        if self.epic_id and self.epic.project_id != self.project_id:
            raise ValidationError({"epic": "O épico pertence a outro projeto."})
