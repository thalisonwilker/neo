import calendar
from datetime import date, timedelta

from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.core.models import OwnedModel


def add_months(d, months):
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


class Task(OwnedModel):
    class Status(models.TextChoices):
        TODO = "todo", "Pendente"
        DOING = "doing", "Em andamento"
        BLOCKED = "blocked", "Bloqueada"
        DONE = "done", "Concluída"

    class Recurrence(models.TextChoices):
        NONE = "none", "Não repete"
        DAILY = "daily", "Diária"
        WEEKLY = "weekly", "Semanal"
        MONTHLY = "monthly", "Mensal"
        YEARLY = "yearly", "Anual"

    PRIORITIES = [(1, "Baixa"), (2, "Média"), (3, "Alta"), (4, "Urgente")]

    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", blank=True)
    project = models.ForeignKey("projects.Project", verbose_name="projeto", null=True, blank=True,
                                on_delete=models.CASCADE, related_name="tasks")
    parent = models.ForeignKey("self", verbose_name="tarefa pai", null=True, blank=True,
                               on_delete=models.CASCADE, related_name="subtasks")
    status = models.CharField("status", max_length=8, choices=Status.choices, default=Status.TODO)
    priority = models.PositiveSmallIntegerField("prioridade", choices=PRIORITIES, default=2)
    due_date = models.DateField("prazo", null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True, editable=False)
    recurrence = models.CharField("repetição", max_length=8, choices=Recurrence.choices, default=Recurrence.NONE)
    recurrence_interval = models.PositiveSmallIntegerField("a cada", default=1)

    class Meta:
        ordering = ["due_date", "-priority", "id"]
        verbose_name = "tarefa"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("tasks:detail", args=[self.pk])

    @property
    def is_inbox(self):
        return self.project_id is None and self.parent_id is None

    @property
    def is_overdue(self):
        return bool(self.due_date and self.status != self.Status.DONE and self.due_date < timezone.localdate())

    def next_due(self):
        base = self.due_date or timezone.localdate()
        n = max(self.recurrence_interval, 1)
        return {
            "daily": lambda: base + timedelta(days=n),
            "weekly": lambda: base + timedelta(weeks=n),
            "monthly": lambda: add_months(base, n),
            "yearly": lambda: add_months(base, 12 * n),
        }[self.recurrence]()

    def set_status(self, status):
        """Muda o status; ao concluir tarefa recorrente, cria a próxima ocorrência."""
        if status == self.status:
            return None
        was_done = self.status == self.Status.DONE
        self.status = status
        new = None
        if status == self.Status.DONE:
            self.completed_at = timezone.now()
            if self.recurrence != self.Recurrence.NONE and not was_done:
                new = Task.objects.create(
                    owner=self.owner, title=self.title, description=self.description, project=self.project,
                    parent=self.parent, priority=self.priority, due_date=self.next_due(),
                    recurrence=self.recurrence, recurrence_interval=self.recurrence_interval)
                for item in self.checklist.all():
                    new.checklist.create(text=item.text, position=item.position)
        else:
            self.completed_at = None
        self.save(update_fields=["status", "completed_at", "updated_at"])
        return new


class ChecklistItem(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="checklist")
    text = models.CharField("item", max_length=200)
    done = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
