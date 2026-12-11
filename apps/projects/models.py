from django.db import models
from django.urls import reverse

from apps.core.models import OwnedModel, Tag

DEFAULT_TYPES = [
    ("Pessoal", "user", "#4263eb"),
    ("Trabalho", "briefcase", "#1c7ed6"),
    ("Empreendedorismo", "rocket", "#f76707"),
    ("Hobby", "palette", "#ae3ec9"),
    ("Estudos", "school", "#0ca678"),
    ("Finanças", "coin", "#2f9e44"),
    ("Saúde e bem-estar", "heartbeat", "#e03131"),
    ("Pesquisa e inovação", "flask", "#7048e8"),
    ("Metas e objetivos", "target", "#f59f00"),
    ("Viagens e eventos", "plane", "#15aabf"),
    ("Família", "home", "#d6336c"),
    ("Criação de conteúdo", "video", "#e8590c"),
    ("Ideias", "bulb", "#fab005"),
    ("Comunidade", "users", "#37b24d"),
]


class ProjectType(OwnedModel):
    name = models.CharField("nome", max_length=60)
    description = models.CharField("descrição", max_length=255, blank=True)
    color = models.CharField("cor", max_length=7, default="#4263eb")
    icon = models.CharField("ícone", max_length=40, default="folder", help_text="Nome de um ícone Tabler (ex.: folder, star, rocket).")
    archived = models.BooleanField("arquivado", default=False)

    class Meta:
        ordering = ["name"]
        verbose_name = "tipo de workspace"
        verbose_name_plural = "tipos de workspace"
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="tipo_unico_por_usuario")]

    def __str__(self):
        return self.name

    @classmethod
    def create_defaults(cls, user):
        for name, icon, color in DEFAULT_TYPES:
            cls.objects.get_or_create(owner=user, name=name, defaults={"icon": icon, "color": color})


class Project(OwnedModel):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planejado"
        ACTIVE = "active", "Ativo"
        PAUSED = "paused", "Pausado"
        DONE = "done", "Concluído"
        ARCHIVED = "archived", "Arquivado"

    class Priority(models.IntegerChoices):
        LOW = 1, "Baixa"
        MEDIUM = 2, "Média"
        HIGH = 3, "Alta"
        URGENT = 4, "Urgente"

    name = models.CharField("nome", max_length=120)
    description = models.TextField("descrição", blank=True)
    type = models.ForeignKey(ProjectType, verbose_name="tipo", on_delete=models.PROTECT, related_name="projects")
    status = models.CharField("status", max_length=10, choices=Status.choices, default=Status.ACTIVE)
    priority = models.PositiveSmallIntegerField("prioridade", choices=Priority.choices, default=Priority.MEDIUM)
    start_date = models.DateField("início", null=True, blank=True)
    due_date = models.DateField("prazo", null=True, blank=True)
    ongoing = models.BooleanField("evolução contínua (sem prazo)", default=False)
    tags = models.ManyToManyField(Tag, blank=True, related_name="projects")
    # --- financeiro (opcional) ---
    finance_enabled = models.BooleanField("usar gestão financeira", default=False)
    finance_currency = models.CharField("moeda padrão", max_length=3, default="BRL",
                                        choices=[("BRL", "Real (R$)"), ("USD", "Dólar (US$)"), ("EUR", "Euro (€)")])
    finance_opening_balance = models.DecimalField("saldo inicial do workspace", max_digits=14, decimal_places=2, default=0,
                                                  help_text="Dinheiro já atribuído ao workspace antes dos registros.")
    # --- épicos / macros ---
    epics_enabled = models.BooleanField("usar épicos/macros", default=True)
    epic_label = models.CharField("nome (singular)", max_length=40, blank=True,
                                  help_text="Ex.: Épico, Macroentrega, Iniciativa. Vazio = padrão do tipo.")
    epic_label_plural = models.CharField("nome (plural)", max_length=40, blank=True)
    progress_method = models.CharField("cálculo de progresso dos épicos", max_length=8, default="count",
                                       choices=[("count", "Por quantidade de tarefas"), ("effort", "Por esforço estimado")])
    effort_unit = models.CharField("unidade de esforço", max_length=8, default="hours",
                                   choices=[("hours", "Horas"), ("points", "Pontos")])

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "workspace"
        verbose_name_plural = "workspaces"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.pk])

    @property
    def progress(self):
        """Todas as tarefas válidas (principais, não canceladas), com ou sem épico."""
        qs = self.tasks.filter(parent__isnull=True).exclude(status="canceled")
        total = qs.count()
        if not total:
            return 100 if self.status == self.Status.DONE else 0
        return round(qs.filter(status="done").count() * 100 / total)

    @property
    def epic_names(self):
        from .modules import default_epic_names
        default = default_epic_names(self.type.name)
        return (self.epic_label or default[0], self.epic_label_plural or default[1])

    @property
    def epic_singular(self):
        return self.epic_names[0]

    @property
    def epic_plural(self):
        return self.epic_names[1]

    @property
    def epic_prefix(self):
        from .modules import normalize
        letters = "".join(c for c in normalize(self.epic_singular) if c.isalpha())
        return (letters[:2] or "EP").upper()
