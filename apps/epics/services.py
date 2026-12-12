"""Regras de negócio dos épicos: progresso, status, hierarquia, movimentação, dependências, roadmap."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, Q
from django.urls import reverse
from django.utils import timezone

from apps.core import timeline
from apps.core.graph import reaches
from apps.core.models import log_activity
from apps.tasks import services as task_services
from apps.tasks.models import Task

from .models import Epic, EpicCriterion, EpicDependency, EpicStatus, Milestone

C = EpicStatus.Category
DEFAULT_STATUSES = [
    ("Backlog", C.BACKLOG, "#94A3B8"), ("Planejado", C.PLANNED, "#3B82F6"), ("Em andamento", C.DOING, "#A78BFA"),
    ("Bloqueado", C.BLOCKED, "#EF4444"), ("Em validação", C.VALIDATION, "#F59E0B"),
    ("Concluído", C.DONE, "#10B981"), ("Cancelado", C.CANCELED, "#64748B"),
]
# categoria atual -> categorias permitidas
TRANSITIONS = {
    C.BACKLOG: {C.PLANNED, C.DOING, C.CANCELED},
    C.PLANNED: {C.BACKLOG, C.DOING, C.BLOCKED, C.CANCELED},
    C.DOING: {C.PLANNED, C.BLOCKED, C.VALIDATION, C.DONE, C.CANCELED},
    C.BLOCKED: {C.PLANNED, C.DOING, C.CANCELED},
    C.VALIDATION: {C.DOING, C.BLOCKED, C.DONE, C.CANCELED},
    C.DONE: {C.DOING},
    C.CANCELED: {C.BACKLOG},
}


def ensure_statuses(project):
    """Cria os status iniciais do projeto na primeira utilização."""
    if not project.epic_statuses.exists():
        EpicStatus.objects.bulk_create([
            EpicStatus(owner=project.owner, project=project, name=n, category=c, color=col, position=i)
            for i, (n, c, col) in enumerate(DEFAULT_STATUSES)])
    return list(project.epic_statuses.all())


def status_for(project, category):
    return next(s for s in ensure_statuses(project) if s.category == category)


# ---------- progresso ----------
def _effort(tid, estimates, children):
    """Esforço da tarefa: sua estimativa; sem ela, a soma das subtarefas (sem contar duas vezes)."""
    est = estimates.get(tid)
    if est:
        return est
    return sum((_effort(c, estimates, children) for c in children.get(tid, ())), Decimal(0))


def epic_stats(epics, today=None):
    """Indicadores de vários épicos com uma consulta de tarefas (sem N+1)."""
    today = today or timezone.localdate()
    epics = list(epics)
    ids = [e.pk for e in epics]
    rows = list(Task.objects.filter(epic_id__in=ids).values(
        "id", "epic_id", "parent_id", "status", "due_date", "estimate", "spent"))
    blocked_ids = task_services.blocked_task_ids([r["id"] for r in rows if r["status"] not in task_services.CLOSED])
    by_epic = defaultdict(list)
    for r in rows:
        by_epic[r["epic_id"]].append(r)
    out = {}
    for e in epics:
        tasks = by_epic.get(e.pk, [])
        estimates = {r["id"]: r["estimate"] for r in tasks}
        children = defaultdict(list)
        for r in tasks:
            if r["parent_id"]:
                children[r["parent_id"]].append(r["id"])
        top = [r for r in tasks if not r["parent_id"] and r["status"] != "canceled"]
        done = [r for r in top if r["status"] == "done"]
        openn = [r for r in top if r["status"] != "done"]
        eff_total = sum((_effort(r["id"], estimates, children) for r in top), Decimal(0))
        eff_done = sum((_effort(r["id"], estimates, children) for r in done), Decimal(0))
        method = e.project.progress_method
        if method == "effort":
            pct = round(eff_done * 100 / eff_total) if eff_total else None
        else:
            pct = round(len(done) * 100 / len(top)) if top else None
        due = sorted(r["due_date"] for r in openn if r["due_date"])
        out[e.pk] = {
            "total": len(top), "done": len(done), "pending": len(openn), "pct": pct,
            "overdue": sum(1 for r in openn if r["due_date"] and r["due_date"] < today),
            "blocked": sum(1 for r in openn if r["status"] == "blocked" or r["id"] in blocked_ids),
            "effort_total": eff_total, "effort_done": eff_done,
            "spent": sum((r["spent"] or 0 for r in tasks), Decimal(0)),
            "next_due": due[0] if due else None, "method": method,
            "no_data": pct is None,
        }
    return out


def epic_flags(epics):
    """Bloqueio do épico: manual (categoria Bloqueado) ou por dependência de épico não concluído."""
    ids = [e.pk for e in epics]
    dep_blocked = set(EpicDependency.objects.filter(epic_id__in=ids, kind="depends")
                      .exclude(other__status__category__in=(C.DONE, C.CANCELED)).values_list("epic_id", flat=True))
    return {e.pk: {"manual": e.status.category == C.BLOCKED, "by_dependency": e.pk in dep_blocked} for e in epics}


def annotate(epics):
    """Anexa `.stats` e `.flags` a cada épico (para templates)."""
    epics = list(epics)
    stats, flags = epic_stats(epics), epic_flags(epics)
    for e in epics:
        e.stats, e.flags = stats[e.pk], flags[e.pk]
        e.is_blocked = e.flags["manual"] or e.flags["by_dependency"]
        e.is_late = bool(e.due_date and not e.status.is_closed and e.due_date < timezone.localdate())
    return epics


# ---------- status ----------
def check_transition(epic, new_status):
    old = epic.status.category
    if new_status.pk == epic.status_id:
        return
    if new_status.project_id != epic.project_id:
        raise ValidationError("Status de outro projeto.")
    if new_status.category not in TRANSITIONS[old]:
        raise ValidationError(f"Transição não permitida: {epic.status.name} → {new_status.name}.")
    if new_status.category == C.DONE:
        pending = [c.text for c in epic.criteria.all() if not c.done]
        if pending:
            raise ValidationError(f"Há {len(pending)} critério(s) de conclusão pendente(s).")
        if epic_open_dependencies(epic):
            raise ValidationError("Há dependências de épicos ainda não concluídos.")


@transaction.atomic
def change_status(epic, new_status, user):
    check_transition(epic, new_status)
    if new_status.pk == epic.status_id:
        return epic
    old = epic.status
    epic.status = new_status
    epic.completed_at = timezone.now() if new_status.is_done else None
    epic.save(update_fields=["status", "completed_at", "updated_at"])
    log_activity(user, f"{epic.code} “{epic.name}”: status {old.name} → {new_status.name}.", epic.project, ref=epic)
    return epic


# ---------- movimentação e ordenação de tarefas ----------
@transaction.atomic
def move_task(task, epic, user):
    """Move uma tarefa principal (com suas subtarefas) para outro épico do mesmo projeto, ou para nenhum."""
    if task.parent_id:
        raise ValidationError("Mova a tarefa principal; as subtarefas acompanham.")
    if epic is not None and (epic.project_id != task.project_id or epic.owner_id != task.owner_id):
        raise ValidationError("O épico precisa ser do mesmo projeto da tarefa.")
    if epic is not None and epic.work_project_id and task.work_project_id not in (None, epic.work_project_id):
        raise ValidationError("O épico pertence a outro projeto.")
    old = task.epic
    last = Task.objects.filter(epic=epic, parent__isnull=True).aggregate(m=Max("position"))["m"] or 0
    task.epic = epic
    if epic is not None and not task.work_project_id:
        task.work_project_id = epic.work_project_id
    task.position = last + 1
    task.save()
    ids = [task.pk]
    while ids:
        Task.objects.filter(parent_id__in=ids).update(epic=epic)
        ids = list(Task.objects.filter(parent_id__in=ids).values_list("pk", flat=True))
    dest = epic.code if epic else "sem épico"
    log_activity(user, f"Tarefa “{task.title}” movida para {dest}.", task.project, ref=epic or old)
    return task


@transaction.atomic
def reorder_task(task, direction):
    """Troca a posição com a tarefa vizinha (up/down) entre as irmãs do mesmo nível."""
    sibs = list(Task.objects.filter(epic=task.epic, parent=task.parent, project=task.project).order_by("position", "id"))
    for i, t in enumerate(sibs):  # normaliza posições
        if t.position != i:
            Task.objects.filter(pk=t.pk).update(position=i)
            t.position = i
    idx = next(i for i, t in enumerate(sibs) if t.pk == task.pk)
    j = idx - 1 if direction == "up" else idx + 1
    if 0 <= j < len(sibs):
        a, b = sibs[idx], sibs[j]
        Task.objects.filter(pk=a.pk).update(position=b.position)
        Task.objects.filter(pk=b.pk).update(position=a.position)


def build_tree(epic=None, tasks=None, blocked=None):
    """Hierarquia tarefa → subtarefas (no máx. 3 níveis) em uma única consulta.
    `blocked`: ids já calculados (para montar várias árvores sem consultas extras)."""
    tasks = list(tasks if tasks is not None else Task.objects.filter(epic=epic).select_related("project"))
    tasks.sort(key=lambda t: (t.position, t.id))
    if blocked is None:
        blocked = task_services.blocked_task_ids([t.pk for t in tasks if t.status not in task_services.CLOSED])
    by_parent = defaultdict(list)
    for t in tasks:
        t.dep_blocked = t.pk in blocked
        t.children = []
        by_parent[t.parent_id].append(t)
    for t in tasks:
        t.children = by_parent.get(t.pk, [])
        for c in t.children:
            c.tree_parent = t
    ids = {t.pk for t in tasks}
    return [t for t in tasks if t.parent_id is None or t.parent_id not in ids]


# ---------- dependências de épicos ----------
def epic_open_dependencies(epic):
    return list(Epic.objects.filter(dependents__epic=epic, dependents__kind="depends")
                .exclude(status__category__in=(C.DONE, C.CANCELED)))


@transaction.atomic
def link_epics(epic, other, relation):
    if epic.pk == other.pk:
        raise ValidationError("Um épico não pode se relacionar com ele mesmo.")
    if epic.project_id != other.project_id or epic.owner_id != other.owner_id:
        raise ValidationError("Os épicos precisam ser do mesmo projeto.")
    if relation not in task_services.RELATIONS:
        raise ValidationError("Tipo de relação inválido.")
    if relation == "blocks":
        epic, other, relation = other, epic, "depends"
    if relation == "depends":
        graph = defaultdict(set)
        for e, o in EpicDependency.objects.filter(kind="depends", epic__project_id=epic.project_id).values_list("epic_id", "other_id"):
            graph[e].add(o)
        if reaches(other.pk, epic.pk, graph):
            raise ValidationError("Essa dependência criaria um ciclo.")
    dep, created = EpicDependency.objects.get_or_create(epic=epic, other=other, kind=relation)
    if not created:
        raise ValidationError("Esse vínculo já existe.")
    return dep


# ---------- criação, duplicação, conversão ----------
def default_status(project):
    return status_for(project, C.PLANNED)


@transaction.atomic
def duplicate_epic(epic, user, with_tasks=True):
    copy = Epic.objects.create(
        owner=epic.owner, project=epic.project, name=f"{epic.name} (cópia)", description=epic.description,
        objective=epic.objective, expected_result=epic.expected_result, assignee=epic.assignee,
        priority=epic.priority, status=status_for(epic.project, C.BACKLOG), color=epic.color, icon=epic.icon,
        estimate=epic.estimate, start_date=epic.start_date, due_date=epic.due_date, work_project=epic.work_project)
    copy.tags.set(epic.tags.all())
    for c in epic.criteria.all():
        EpicCriterion.objects.create(epic=copy, text=c.text, position=c.position)
    if with_tasks:
        mapping = {}
        for t in sorted(epic.tasks.all(), key=lambda t: (t.depth, t.position, t.pk)):
            mapping[t.pk] = Task.objects.create(
                owner=t.owner, project=t.project, epic=copy, parent=mapping.get(t.parent_id), title=t.title,
                description=t.description, priority=t.priority, due_date=t.due_date, start_date=t.start_date,
                estimate=t.estimate, acceptance_criteria=t.acceptance_criteria, position=t.position,
                work_project=t.work_project)
    log_activity(user, f"{copy.code} “{copy.name}” criado a partir de {epic.code}.", copy.project, ref=copy)
    return copy


@transaction.atomic
def convert_task_to_epic(task, user):
    """Transforma uma tarefa complexa em épico: conteúdo, subtarefas, checklist e anotações são preservados."""
    if not task.project_id:
        raise ValidationError("Só é possível converter tarefas que pertencem a um projeto.")
    if task.parent_id:
        raise ValidationError("Converta a tarefa principal, não uma subtarefa.")
    project = task.project
    cat = C.DONE if task.status == "done" else C.DOING if task.status in ("doing", "blocked") else C.PLANNED
    epic = Epic.objects.create(
        owner=task.owner, project=project, name=task.title, description=task.description,
        expected_result=task.acceptance_criteria, priority=min(task.priority, 4), status=status_for(project, cat),
        start_date=task.start_date, due_date=task.due_date, estimate=task.estimate, work_project=task.work_project,
        completed_at=task.completed_at if cat == C.DONE else None)
    for i, item in enumerate(task.checklist.all()):
        EpicCriterion.objects.create(epic=epic, text=item.text, done=item.done, position=i)
    # subtarefas viram tarefas do novo épico
    kids = list(Task.objects.filter(parent=task).order_by("position", "id"))
    for i, k in enumerate(kids):
        Task.objects.filter(pk=k.pk).update(parent=None, epic=epic, position=i)
        sub = [k.pk]
        while sub:
            Task.objects.filter(parent_id__in=sub).update(epic=epic)
            sub = list(Task.objects.filter(parent_id__in=sub).values_list("pk", flat=True))
    task.notes.update(epic=epic, task=None)
    title = task.title
    task.delete()
    log_activity(user, f"Tarefa “{title}” convertida em {epic.code}.", project, ref=epic)
    return epic


# ---------- roadmap ----------
def roadmap_project_items(projects):
    """Visão do workspace: um item por projeto, com o progresso que o próprio projeto já calcula."""
    return [timeline.item("project", p.name, url=p.get_absolute_url(), start=p.start_date, end=p.due_date,
                          ongoing=p.ongoing, pct=p.progress, done=p.status == p.Status.DONE, late=p.is_late,
                          status=p.get_status_display() if p.status in p.CLOSED_STATUSES else "")
            for p in projects]


def roadmap_items(epics, milestones):
    """Visão do projeto: épicos (já anotados por `annotate`) e marcos."""
    deps = defaultdict(list)
    for dep in EpicDependency.objects.filter(epic__in=epics, kind="depends").select_related("other", "other__project"):
        deps[dep.epic_id].append(dep.other.code)
    items = [timeline.item("epic", e.name, code=e.code, url=e.get_absolute_url(), start=e.start_date, end=e.due_date,
                           pct=e.stats["pct"], done=e.status.is_done, late=e.is_late,
                           status=e.status.name if e.status.is_closed else "", depends=deps.get(e.pk, []))
             for e in epics]
    items += [timeline.item("milestone", m.name, url=reverse("epics:milestone_edit", args=[m.project_id, m.pk]),
                            end=m.due_date, done=m.status == m.Status.DONE, late=m.is_late) for m in milestones]
    return items


# ---------- widgets (dashboards) ----------
ACTIVE_CATS = (C.DOING, C.VALIDATION, C.BLOCKED)


def _live_epics(user, project=None):
    qs = (Epic.objects.filter(owner=user, archived=False, project__epics_enabled=True)
          .exclude(project__status="archived").select_related("status", "project", "project__type"))
    return qs.filter(project=project) if project else qs


def project_epics_in_progress(project, limit=5, work_project=None):
    qs = _live_epics(project.owner, project).filter(status__category__in=ACTIVE_CATS)
    if work_project:
        qs = qs.filter(work_project=work_project)
    return annotate(qs.order_by("due_date", "number")[:limit])


@transaction.atomic
def sync_work_project(epic, old_id=None):
    """Leva tarefas, marcos, anotações e movimentações do épico para o projeto dele."""
    new_id = epic.work_project_id
    same = Q(work_project__isnull=True) | Q(work_project_id=old_id or new_id)
    epic.milestones.update(work_project_id=new_id)
    if new_id:
        for related in (epic.tasks, epic.notes, epic.finance_transactions, epic.finance_budgets):
            related.filter(same).update(work_project_id=new_id)


def global_widget(user, limit=5):
    """Resumo opcional da Home: em andamento, atrasados, bloqueados e próximas macroentregas."""
    today = timezone.localdate()
    live = list(_live_epics(user))
    if not live:
        return None
    annotated = annotate([e for e in live if not e.status.is_closed])
    progress = [e for e in annotated if e.status.category in ACTIVE_CATS]
    overdue = [e for e in annotated if e.is_late]
    blocked = [e for e in annotated if e.is_blocked]
    upcoming = [{"kind": "epic", "title": f"{e.code} {e.name}", "date": e.due_date, "url": e.get_absolute_url(), "late": e.is_late}
                for e in annotated if e.due_date]
    for m in Milestone.objects.filter(owner=user, status="pending", project__epics_enabled=True).select_related("project"):
        upcoming.append({"kind": "milestone", "title": m.name, "date": m.due_date, "late": m.is_late,
                         "url": m.project.get_absolute_url()})
    upcoming.sort(key=lambda x: x["date"])
    return {"in_progress": progress, "overdue": overdue, "blocked": blocked, "upcoming": upcoming[:limit]}
