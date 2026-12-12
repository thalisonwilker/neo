"""Projeto: entrega dentro de um Workspace (o `projects.Project` legado é o Workspace)."""
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import OwnedModel, Tag

DEFAULT_COLOR = "#4263eb"
DEFAULT_ICON = "folder"
PRIORITIES = [(1, "Baixa"), (2, "Média"), (3, "Alta"), (4, "Urgente")]
ICONS = [
    ("folder", "Pasta"), ("world-www", "Web"), ("device-mobile", "Mobile"), ("api", "API"), ("server", "Servidor"),
    ("database", "Dados"), ("robot", "Automação"), ("cpu", "Firmware"), ("flask", "Pesquisa"), ("school", "Estudo"),
    ("rocket", "Lançamento"), ("briefcase", "Negócio"), ("palette", "Design"), ("bulb", "Ideia"), ("tool", "Ferramenta"),
]


def unique_slug(workspace_id, name, exclude_pk=None, model=None):
    """Slug único dentro do workspace; colisões recebem sufixo -2, -3…"""
    qs = (model or WorkProject).objects.filter(workspace_id=workspace_id).exclude(pk=exclude_pk)
    base = slugify(name)[:150] or "projeto"
    slug, n = base, 2
    while qs.filter(slug=slug).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


class WorkProject(OwnedModel):
    class Status(models.TextChoices):
        IDEA = "idea", "Ideia"
        PLANNED = "planned", "Planejamento"
        ACTIVE = "active", "Em andamento"
        PAUSED = "paused", "Pausado"
        BLOCKED = "blocked", "Bloqueado"
        DONE = "done", "Concluído"
        CANCELED = "canceled", "Cancelado"

    CLOSED_STATUSES = (Status.DONE, Status.CANCELED)

    class Kind(models.TextChoices):
        WEB = "web", "Aplicação web"
        MOBILE = "mobile", "Aplicativo mobile"
        API = "api", "API / Backend"
        SITE = "site", "Site"
        INFRA = "infra", "Infraestrutura"
        AUTOMATION = "automation", "Automação"
        FIRMWARE = "firmware", "Firmware"
        RESEARCH = "research", "Pesquisa"
        STUDY = "study", "Estudo"
        OTHER = "other", "Outro"

    workspace = models.ForeignKey("projects.Project", verbose_name="workspace", on_delete=models.CASCADE,
                                  related_name="work_projects")
    # --- identificação ---
    name = models.CharField("nome", max_length=160)
    slug = models.SlugField("slug", max_length=180, blank=True, editable=False)
    kind = models.CharField("tipo de projeto", max_length=12, choices=Kind.choices, default=Kind.OTHER)
    summary = models.CharField("descrição resumida", max_length=255, blank=True)
    description = models.TextField("descrição detalhada", blank=True)
    color = models.CharField("cor", max_length=7, default=DEFAULT_COLOR,
                             validators=[RegexValidator(r"^#[0-9a-fA-F]{6}$", "Cor inválida.")])
    icon = models.CharField("ícone", max_length=40, choices=ICONS, default=DEFAULT_ICON)
    tags = models.ManyToManyField(Tag, blank=True, related_name="work_projects")
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.ACTIVE)
    priority = models.PositiveSmallIntegerField("prioridade", choices=PRIORITIES, default=2)
    favorite = models.BooleanField("projeto favorito", default=False)
    archived = models.BooleanField("arquivado", default=False)  # "Arquivado" preserva o status anterior
    # --- planejamento ---
    objective = models.TextField("objetivo principal", blank=True)
    context = models.TextField("contexto e justificativa", blank=True)
    scope = models.TextField("escopo", blank=True)
    expected_results = models.TextField("resultados esperados", blank=True)
    success_criteria = models.TextField("critérios de sucesso", blank=True)
    constraints = models.TextField("restrições", blank=True)
    risks = models.TextField("riscos conhecidos", blank=True)
    start_date = models.DateField("data de início", null=True, blank=True)
    due_date = models.DateField("prazo previsto", null=True, blank=True)
    ongoing = models.BooleanField("evolução contínua (sem data de conclusão)", default=False)

    PLANNING_FIELDS = ("objective", "context", "scope", "expected_results", "success_criteria", "constraints", "risks")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "projeto"
        verbose_name_plural = "projetos"
        constraints = [
            models.UniqueConstraint(fields=["workspace", "name"], name="workproject_nome_unico_no_workspace"),
            models.UniqueConstraint(fields=["workspace", "slug"], name="workproject_slug_unico_no_workspace"),
        ]
        indexes = [models.Index(fields=["workspace", "status"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:  # definido na criação; renomear não muda o slug
            self.slug = unique_slug(self.workspace_id, self.name, self.pk)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = {*kwargs["update_fields"], "slug"}
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("workprojects:detail", args=[self.workspace_id, self.pk])

    @property
    def status_key(self):
        """Status exibido: arquivado prevalece sobre o status de trabalho."""
        return "archived" if self.archived else self.status

    @property
    def status_label(self):
        return "Arquivado" if self.archived else self.get_status_display()

    @property
    def progress(self):
        qs = self.tasks.exclude(status="canceled")
        total = qs.count()
        if not total:
            return 100 if self.status == self.Status.DONE else 0
        return round(qs.filter(status="done").count() * 100 / total)

    @property
    def is_late(self):
        return bool(not self.ongoing and self.due_date and self.due_date < timezone.localdate()
                    and self.status not in self.CLOSED_STATUSES)

    @property
    def planning_sections(self):
        """(rótulo, texto) dos campos de planejamento preenchidos."""
        return [(self._meta.get_field(f).verbose_name.capitalize(), getattr(self, f))
                for f in self.PLANNING_FIELDS if getattr(self, f)]
