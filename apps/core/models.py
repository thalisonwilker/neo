from django.conf import settings
from django.db import models


class OwnedQuerySet(models.QuerySet):
    def for_user(self, user):
        return self.filter(owner=user)


class OwnedModel(models.Model):
    """Base de todo dado de usuário: isolamento por `owner`."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+", editable=False)
    created_at = models.DateTimeField("criado em", auto_now_add=True)
    updated_at = models.DateTimeField("atualizado em", auto_now=True)

    objects = OwnedQuerySet.as_manager()

    class Meta:
        abstract = True


class Tag(OwnedModel):
    name = models.CharField("nome", max_length=40)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["owner", "name"], name="tag_unica_por_usuario")]

    def __str__(self):
        return self.name


class Activity(OwnedModel):
    """Histórico de atividades (projetos, tarefas etc.)."""

    description = models.CharField("descrição", max_length=255)
    project = models.ForeignKey("projects.Project", null=True, blank=True, on_delete=models.CASCADE, related_name="activities")

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "atividades"

    def __str__(self):
        return self.description


def log_activity(user, description, project=None):
    return Activity.objects.create(owner=user, description=description[:255], project=project)
