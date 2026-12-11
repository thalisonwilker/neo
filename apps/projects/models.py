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
        verbose_name = "tipo de projeto"
        verbose_name_plural = "tipos de projeto"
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

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "projeto"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("projects:detail", args=[self.pk])

    @property
    def progress(self):
        qs = self.tasks.filter(parent__isnull=True)
        total = qs.count()
        if not total:
            return 100 if self.status == self.Status.DONE else 0
        return round(qs.filter(status="done").count() * 100 / total)
