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
        CANCELED = "canceled", "Cancelada"

    class Recurrence(models.TextChoices):
        NONE = "none", "Não repete"
        DAILY = "daily", "Diária"
        WEEKLY = "weekly", "Semanal"
        MONTHLY = "monthly", "Mensal"
        YEARLY = "yearly", "Anual"

    PRIORITIES = [(1, "Baixa"), (2, "Média"), (3, "Alta"), (4, "Urgente")]

    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", blank=True)
    project = models.ForeignKey("projects.Project", verbose_name="workspace", null=True, blank=True,
                                on_delete=models.CASCADE, related_name="tasks")
    work_project = models.ForeignKey("workprojects.WorkProject", verbose_name="projeto", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="tasks")
    parent = models.ForeignKey("self", verbose_name="tarefa pai", null=True, blank=True,
                               on_delete=models.CASCADE, related_name="subtasks")
    status = models.CharField("status", max_length=8, choices=Status.choices, default=Status.TODO)
    priority = models.PositiveSmallIntegerField("prioridade", choices=PRIORITIES, default=2)
    due_date = models.DateField("prazo", null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True, editable=False)
    started_at = models.DateTimeField("iniciada em", null=True, blank=True, editable=False)  # 1ª entrada em "Fazendo"
    recurrence = models.CharField("repetição", max_length=8, choices=Recurrence.choices, default=Recurrence.NONE)
    recurrence_interval = models.PositiveSmallIntegerField("a cada", default=1)
    # --- épicos e tarefas complexas ---
    epic = models.ForeignKey("epics.Epic", verbose_name="épico", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="tasks")
    milestone = models.ForeignKey("epics.Milestone", verbose_name="marco", null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name="tasks")
    start_date = models.DateField("início", null=True, blank=True)
    estimate = models.DecimalField("estimativa de esforço", max_digits=8, decimal_places=2, null=True, blank=True)
    spent = models.DecimalField("tempo realizado", max_digits=8, decimal_places=2, default=0)
    acceptance_criteria = models.TextField("critérios de aceitação", blank=True)
    position = models.PositiveIntegerField("ordem", default=0)

    class Meta:
        ordering = ["due_date", "-priority", "id"]
        verbose_name = "tarefa"
        indexes = [models.Index(fields=["epic", "position"]), models.Index(fields=["project", "status"])]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("tasks:detail", args=[self.pk])

    MAX_DEPTH = 2  # tarefa principal (0) + até 2 subníveis

    @property
    def depth(self):
        """Nível na hierarquia: 0 = principal, 1 = subtarefa, 2 = sub-subtarefa."""
        d, node = 0, self
        while node.parent_id:
            d += 1
            node = node.parent
            if d > 50:  # proteção contra ciclos corrompidos
                break
        return d

    @property
    def can_have_subtasks(self):
        return self.depth < self.MAX_DEPTH

    @property
    def duration(self):
        """Tempo desde a 1ª entrada em "Fazendo" até a conclusão (ou até agora, se ainda em andamento)."""
        if not self.started_at:
            return None
        end = self.completed_at if self.status == self.Status.DONE else \
            timezone.now() if self.status == self.Status.DOING else None
        return max(end - self.started_at, timedelta()) if end else None

    @property
    def duration_label(self):
        if self.duration is None:
            return ""
        minutes = int(self.duration.total_seconds() // 60)
        days, hours, minutes = minutes // 1440, minutes % 1440 // 60, minutes % 60
        if days:
            return f"{days} d {hours} h" if hours else f"{days} d"
        if hours:
            return f"{hours} h {minutes} min" if minutes else f"{hours} h"
        return f"{minutes} min" if minutes else "menos de 1 min"

    def save(self, *args, **kwargs):
        if self._state.adding and self.status == self.Status.DOING and not self.started_at:
            self.started_at = timezone.now()
        # integridade: o épico precisa ser do mesmo projeto; subtarefas seguem o épico da tarefa pai
        if self.parent_id:
            self.epic_id = self.parent.epic_id
        elif self.epic_id and self.epic.project_id != self.project_id:
            self.epic = None
        if not self.work_project_id and self.epic_id and self.epic.work_project_id and kwargs.get("update_fields") is None:
            self.work_project_id = self.epic.work_project_id
        super().save(*args, **kwargs)
        update_fields = kwargs.get("update_fields")
        if update_fields is None or "project" in update_fields or "project_id" in update_fields:
            self._propagate_project()

    def _propagate_project(self):
        """Subtarefas sempre acompanham o projeto da tarefa pai."""
        level = [self.pk]
        while level:
            Task.objects.filter(parent_id__in=level).exclude(project_id=self.project_id, epic_id=self.epic_id).update(
                project_id=self.project_id, epic_id=self.epic_id)
            level = list(Task.objects.filter(parent_id__in=level).values_list("pk", flat=True))

    def height(self):
        """Quantos níveis de descendentes esta tarefa tem abaixo de si."""
        h, level = 0, [self.pk] if self.pk else []
        while level:
            level = list(Task.objects.filter(parent_id__in=level).values_list("pk", flat=True))
            if level:
                h += 1
        return h

    def descendants(self):
        """Lista (tarefa, nível relativo) em ordem de árvore."""
        out = []

        def walk(node, lvl):
            for child in node.subtasks.all():
                out.append((child, lvl))
                walk(child, lvl + 1)
        walk(self, 1)
        return out

    def ancestors(self):
        chain, node = [], self.parent
        while node is not None and len(chain) < 10:
            chain.append(node)
            node = node.parent
        return chain[::-1]

    @property
    def is_inbox(self):
        return self.project_id is None and self.parent_id is None

    @property
    def code(self):
        return f"T-{self.pk}"

    @property
    def board_column(self):
        """Coluna do quadro: 'todo' (A fazer), 'doing' (Fazendo), 'late' (Em atraso, derivada do prazo) ou 'done'."""
        if self.status == self.Status.DONE:
            return "done"
        if self.status == self.Status.CANCELED:
            return None
        if self.due_date and self.due_date < timezone.localdate():
            return "late"
        return "doing" if self.status == self.Status.DOING else "todo"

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
        if status == self.Status.DOING and not self.started_at:
            self.started_at = timezone.now()
        new = None
        if status == self.Status.DONE:
            self.completed_at = timezone.now()
            if self.recurrence != self.Recurrence.NONE and not was_done:
                new = Task.objects.create(
                    owner=self.owner, title=self.title, description=self.description, project=self.project,
                    work_project=self.work_project,
                    parent=self.parent, priority=self.priority, due_date=self.next_due(), epic=self.epic,
                    estimate=self.estimate, position=self.position,
                    recurrence=self.recurrence, recurrence_interval=self.recurrence_interval)
                for item in self.checklist.all():
                    new.checklist.create(text=item.text, position=item.position)
        else:
            self.completed_at = None
        self.save(update_fields=["status", "started_at", "completed_at", "updated_at"])
        return new


class ChecklistItem(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="checklist")
    text = models.CharField("item", max_length=200)
    done = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]


class TaskDependency(models.Model):
    """`task` depende de `other` (kind=depends) ou está relacionada a ela (kind=related).
    "A bloqueia B" é armazenado como "B depende de A"."""

    class Kind(models.TextChoices):
        DEPENDS = "depends", "Depende de"
        RELATED = "related", "Relacionado a"

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="dependencies")
    other = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="dependents")
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.DEPENDS)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["task", "other", "kind"], name="task_dep_unica"),
            models.CheckConstraint(condition=~models.Q(task=models.F("other")), name="task_dep_sem_autorreferencia"),
        ]


class TaskComment(OwnedModel):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    body = models.TextField("comentário")

    class Meta:
        ordering = ["created_at", "id"]
