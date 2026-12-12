"""Regras de dependência entre tarefas (reutilizáveis por views e por apps que agregam)."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q

from apps.core.graph import reaches
from apps.workprojects.models import WorkProject

from .models import Task, TaskDependency

CLOSED = ("done", "canceled")
RELATIONS = {"depends": "Depende de", "blocks": "Bloqueia", "related": "Relacionado a"}


def _depends_graph(project_id):
    graph = {}
    rows = TaskDependency.objects.filter(kind="depends", task__project_id=project_id).values_list("task_id", "other_id")
    for t, o in rows:
        graph.setdefault(t, set()).add(o)
    return graph


@transaction.atomic
def link(task, other, relation):
    """Cria o vínculo `task <relation> other`. "bloqueia" é gravado como "other depende de task"."""
    if relation not in RELATIONS:
        raise ValidationError("Tipo de relação inválido.")
    if task.pk == other.pk:
        raise ValidationError("Uma tarefa não pode se relacionar com ela mesma.")
    if task.owner_id != other.owner_id or not task.project_id or task.project_id != other.project_id:
        raise ValidationError("As tarefas precisam pertencer ao mesmo projeto.")
    if relation == "blocks":
        task, other, relation = other, task, "depends"
    if relation == "depends":
        if reaches(other.pk, task.pk, _depends_graph(task.project_id)):
            raise ValidationError("Essa dependência criaria um ciclo.")
    dep, created = TaskDependency.objects.get_or_create(task=task, other=other, kind=relation)
    if not created:
        raise ValidationError("Esse vínculo já existe.")
    return dep


def available_work_projects(task):
    """Projetos que podem receber a tarefa. Subtarefa fica limitada ao workspace da tarefa pai."""
    qs = (WorkProject.objects.filter(owner_id=task.owner_id)
          .filter(Q(archived=False) & ~Q(workspace__status="archived") | Q(pk=task.work_project_id))
          .select_related("workspace").order_by("workspace__name", "workspace_id", "name"))
    if task.parent_id:
        qs = qs.filter(workspace_id=task.parent.project_id)
    return qs


@transaction.atomic
def set_work_project(task, work_project):
    """Define (ou remove, com None) o projeto da tarefa; o workspace passa a ser o do projeto.
    Retorna True quando a tarefa mudou de workspace."""
    old_id, old_workspace_id = task.work_project_id, task.project_id
    workspace = work_project.workspace if work_project else task.project
    moved = old_workspace_id != (workspace.pk if workspace else None)
    subtasks = [t for t, _ in task.descendants()]
    ids = [task.pk, *(t.pk for t in subtasks)]
    if moved and TaskDependency.objects.filter(Q(task_id__in=ids) & ~Q(other_id__in=ids)
                                               | Q(other_id__in=ids) & ~Q(task_id__in=ids)).exists():
        raise ValidationError("Remova os vínculos com outras tarefas antes de mudar de workspace.")
    task.work_project = work_project
    task.project = workspace
    if moved:
        task.milestone = None
    # épico e marco de outro projeto não acompanham a tarefa
    if task.epic_id and task.epic.work_project_id not in (None, task.work_project_id):
        task.epic = None
    if task.milestone_id and task.milestone.work_project_id not in (None, task.work_project_id):
        task.milestone = None
    task.save()  # propaga o workspace (e o épico) para as subtarefas
    # Subtarefas acompanham a pai, exceto as que já estão em outro projeto do mesmo workspace.
    follow = [t.pk for t in subtasks if moved or t.work_project_id in (None, old_id)]
    Task.objects.filter(pk__in=follow).update(work_project=work_project)
    if moved:
        Task.objects.filter(pk__in=ids).update(milestone=None)
    return moved


def pending_dependencies(task):
    """Tarefas das quais `task` depende e que ainda não foram encerradas."""
    return list(Task.objects.filter(dependents__task=task, dependents__kind="depends").exclude(status__in=CLOSED))


def blocked_task_ids(task_ids):
    """Subconjunto de `task_ids` bloqueado por dependência pendente (uma consulta)."""
    ids = list(task_ids)
    if not ids:
        return set()
    return set(TaskDependency.objects.filter(task_id__in=ids, kind="depends").exclude(other__status__in=CLOSED)
               .values_list("task_id", flat=True))


def blockers_of(task):
    """Tarefas que `task` bloqueia (dependentes ainda abertos)."""
    return list(Task.objects.filter(dependencies__other=task, dependencies__kind="depends").exclude(status__in=CLOSED))


def open_subtasks(task):
    """Subtarefas (em todos os níveis) ainda não encerradas."""
    return [t for t, _ in task.descendants() if t.status not in CLOSED]


@transaction.atomic
def complete_subtasks(task):
    """Conclui as subtarefas abertas, respeitando dependências. Retorna (concluídas, ainda bloqueadas)."""
    done, left = [], open_subtasks(task)
    while left:
        ready = [t for t in left if not pending_dependencies(t)]
        if not ready:
            break
        for t in ready:
            t.set_status(Task.Status.DONE)
        done += ready
        left = [t for t in left if t not in ready]
    return done, left
