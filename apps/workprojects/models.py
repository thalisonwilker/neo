"""Projeto: entrega dentro de um Workspace (o `projects.Project` legado é o Workspace)."""
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import OwnedModel, Tag

from .validators import reject_secrets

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

    class TaskProvider(models.TextChoices):
        NONE = "", "Nenhum (só o Neo)"
        GITHUB_PROJECTS = "github_projects", "GitHub Projects"
        GITHUB_ISSUES = "github_issues", "GitHub Issues"
        TRELLO = "trello", "Trello"
        OCARA = "ocara", "Ocara"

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
    # --- gestão de tarefas (só o registro; a sincronização é a US6) ---
    task_provider = models.CharField("provedor", max_length=20, choices=TaskProvider.choices, blank=True)
    task_url = models.URLField("URL do quadro ou projeto", blank=True, validators=[reject_secrets])
    task_ref = models.CharField("identificador do projeto ou quadro", max_length=120, blank=True,
                                validators=[reject_secrets])
    # --- infraestrutura e financeiro ---
    stack = models.CharField("stack tecnológica", max_length=255, blank=True, validators=[reject_secrets])
    budget_initial = models.DecimalField("orçamento inicial", max_digits=14, decimal_places=2, null=True, blank=True,
                                         validators=[MinValueValidator(0)])
    budget_max = models.DecimalField("orçamento máximo", max_digits=14, decimal_places=2, null=True, blank=True,
                                     validators=[MinValueValidator(0)])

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
    def stack_list(self):
        return [t.strip() for t in self.stack.split(",") if t.strip()]

    @property
    def planning_sections(self):
        """(rótulo, texto) dos campos de planejamento preenchidos."""
        return [(self._meta.get_field(f).verbose_name.capitalize(), getattr(self, f))
                for f in self.PLANNING_FIELDS if getattr(self, f)]


ENVIRONMENTS = [("production", "Produção"), ("staging", "Homologação"), ("development", "Desenvolvimento"),
                ("other", "Outro")]


class ProjectItem(OwnedModel):
    """Base dos itens cadastrados no projeto. Nenhum campo é obrigatório: o nome é deduzido."""

    NAME_FROM = ()
    name = models.CharField("nome", max_length=160, blank=True, validators=[reject_secrets])

    class Meta:
        abstract = True
        ordering = ["created_at", "pk"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.name:
            found = next((getattr(self, f) for f in self.NAME_FROM if getattr(self, f)), "")
            self.name = (found.split("://")[-1].rstrip("/") or self._meta.verbose_name.capitalize())[:160]
        super().save(*args, **kwargs)


class PrimaryItem(ProjectItem):
    is_primary = models.BooleanField("principal", default=False)

    class Meta(ProjectItem.Meta):
        abstract = True

    def validate_constraints(self, exclude=None):
        """O formset troca o principal antes de gravar; validar linha a linha recusaria a troca."""


class Repository(PrimaryItem):
    class Provider(models.TextChoices):
        NONE = "", "Nenhum"
        GITHUB = "github", "GitHub"
        BITBUCKET = "bitbucket", "Bitbucket"

    NAME_FROM = ("url",)
    project = models.ForeignKey(WorkProject, on_delete=models.CASCADE, related_name="repositories")
    provider = models.CharField("provedor", max_length=12, choices=Provider.choices, blank=True)
    url = models.URLField("URL", blank=True, validators=[reject_secrets])
    owner_name = models.CharField("proprietário ou organização", max_length=120, blank=True,
                                  validators=[reject_secrets])
    default_branch = models.CharField("branch principal", max_length=120, blank=True, validators=[reject_secrets])
    purpose = models.CharField("finalidade", max_length=160, blank=True, validators=[reject_secrets])
    description = models.TextField("descrição", blank=True, validators=[reject_secrets])

    class Meta(PrimaryItem.Meta):
        verbose_name = "repositório"
        constraints = [models.UniqueConstraint(fields=["project"], condition=models.Q(is_primary=True),
                                               name="repository_um_principal")]


class Domain(PrimaryItem):
    NAME_FROM = ("domain", "url")
    project = models.ForeignKey(WorkProject, on_delete=models.CASCADE, related_name="domains")
    domain = models.CharField("domínio", max_length=253, blank=True, validators=[reject_secrets])
    url = models.URLField("URL", blank=True, validators=[reject_secrets])
    environment = models.CharField("ambiente", max_length=12, choices=[("", "—"), *ENVIRONMENTS], blank=True)
    purpose = models.CharField("finalidade", max_length=160, blank=True, validators=[reject_secrets])
    registrar = models.CharField("registrador", max_length=120, blank=True, validators=[reject_secrets])
    dns_provider = models.CharField("provedor de DNS", max_length=120, blank=True, validators=[reject_secrets])
    renewal_date = models.DateField("data de renovação", null=True, blank=True)
    renewal_cost = models.DecimalField("custo de renovação", max_digits=14, decimal_places=2, null=True, blank=True,
                                       validators=[MinValueValidator(0)])
    auto_renew = models.BooleanField("renovação automática", default=False)

    class Meta(PrimaryItem.Meta):
        verbose_name = "domínio"
        constraints = [models.UniqueConstraint(fields=["project"], condition=models.Q(is_primary=True),
                                               name="domain_um_principal")]


class Resource(ProjectItem):
    BILLING = [("", "—"), ("monthly", "Mensal"), ("quarterly", "Trimestral"), ("yearly", "Anual"),
               ("once", "Pagamento único")]
    STATUSES = [("active", "Ativo"), ("planned", "Planejado"), ("inactive", "Inativo"), ("retired", "Desativado")]

    NAME_FROM = ("address", "provider", "kind")
    project = models.ForeignKey(WorkProject, on_delete=models.CASCADE, related_name="resources")
    kind = models.CharField("tipo de recurso", max_length=80, blank=True, validators=[reject_secrets])
    provider = models.CharField("provedor", max_length=120, blank=True, validators=[reject_secrets])
    environment = models.CharField("ambiente", max_length=12, choices=[("", "—"), *ENVIRONMENTS], blank=True)
    address = models.CharField("hostname ou URL", max_length=255, blank=True, validators=[reject_secrets])
    status = models.CharField("status", max_length=10, choices=STATUSES, default="active")
    cost = models.DecimalField("custo recorrente", max_digits=14, decimal_places=2, null=True, blank=True,
                               validators=[MinValueValidator(0)])
    billing_period = models.CharField("periodicidade", max_length=10, choices=BILLING, blank=True)
    renewal_date = models.DateField("data de renovação", null=True, blank=True)
    description = models.TextField("descrição", blank=True, validators=[reject_secrets])

    class Meta(ProjectItem.Meta):
        verbose_name = "recurso"
