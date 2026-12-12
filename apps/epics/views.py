from collections import defaultdict
from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core import timeline
from apps.core.models import Activity, log_activity
from apps.projects.models import Project
from apps.tasks import services as task_services
from apps.tasks.models import Task
from apps.workprojects.context import current_project
from apps.workprojects.models import WorkProject

from . import services as svc
from .forms import EpicForm, MilestoneForm, StatusForm
from .models import Epic, EpicCriterion, EpicDependency, EpicStatus, Milestone


# ---------- helpers ----------
def _project(request, project_pk):
    """Projeto do usuário com o módulo de épicos habilitado (senão 404; os dados são preservados)."""
    p = get_object_or_404(Project.objects.select_related("type"), pk=project_pk, owner=request.user)
    if not p.epics_enabled:
        raise Http404("Módulo de épicos desabilitado neste projeto.")
    svc.ensure_statuses(p)
    return p


def _epic(request, project, pk):
    return get_object_or_404(Epic.objects.select_related("project", "project__type", "status"),
                             pk=pk, project=project, owner=request.user)


def _crumbs(project, *tail):
    return [("Projetos", reverse("projects:list")), (project.name, project.get_absolute_url()),
            *[(label, url) for label, url in tail]]


def _fail(request, exc, htmx_ctx=None):
    msg = " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
    messages.error(request, msg)


def _back(request, fallback):
    nxt = request.POST.get("next", "")
    return redirect(nxt if nxt.startswith("/") else fallback)


def _in_context(request, project, qs):
    """Restringe ao projeto selecionado no cabeçalho (sem seleção, o workspace inteiro)."""
    selected = current_project(request, project)
    return qs.filter(work_project=selected) if selected else qs


# ---------- listagem (lista / kanban / roadmap) ----------
def _filtered(request, project):
    g = request.GET
    qs = Epic.objects.filter(project=project, owner=request.user).select_related("status", "project", "project__type") \
        .prefetch_related("tags")
    qs = qs if g.get("arquivados") == "1" else qs.filter(archived=False)
    qs = _in_context(request, project, qs)
    if g.get("status", "").isdigit():
        qs = qs.filter(status_id=g["status"])
    if g.get("prioridade", "").isdigit():
        qs = qs.filter(priority=g["prioridade"])
    if g.get("responsavel"):
        qs = qs.filter(assignee=g["responsavel"])
    if g.get("tag"):
        qs = qs.filter(tags__name=g["tag"])
    today = timezone.localdate()
    prazo = g.get("prazo")
    if prazo == "atrasados":
        qs = qs.filter(due_date__lt=today).exclude(status__category__in=("done", "canceled"))
    elif prazo == "30":
        qs = qs.filter(due_date__range=(today, today + timedelta(days=30)))
    elif prazo == "sem":
        qs = qs.filter(due_date__isnull=True)
    return qs.distinct()


def _roadmap_context(request, project, epics):
    """Sem projeto selecionado, o Roadmap mostra os projetos; com projeto, os épicos e marcos dele."""
    selected = current_project(request, project)
    milestones = Milestone.objects.filter(project=project, owner=request.user)
    ctx = {"zooms": [(k, v[0]) for k, v in timeline.ZOOMS.items()]}
    if selected:
        items = svc.roadmap_items(epics, list(milestones.filter(work_project=selected)))
        ctx["road_level"] = "epics"
    else:
        items = svc.roadmap_project_items(
            WorkProject.objects.for_user(request.user).filter(workspace=project, archived=False))
        ctx["road_level"] = "projects"
        ctx["loose_epics"] = Epic.objects.filter(project=project, owner=request.user, archived=False,
                                                 work_project__isnull=True).count()
        ctx["loose_milestones"] = milestones.filter(work_project__isnull=True).count()
    ctx["road"] = timeline.build(items, request.GET.get("zoom", "month"))
    return ctx


def epic_list(request, project_pk, mode=None):
    project = _project(request, project_pk)
    mode = mode or request.GET.get("vista", "lista")
    mode = mode if mode in ("lista", "kanban", "roadmap") else "lista"
    epics = svc.annotate(_filtered(request, project))
    in_context = _in_context(request, project, Epic.objects.filter(project=project, owner=request.user))
    loose = Task.objects.filter(project=project, epic__isnull=True, parent__isnull=True)
    ctx = {"project": project, "mode": mode, "epics": epics,
           "breadcrumbs": _crumbs(project, (project.epic_plural if mode != "roadmap" else "Roadmap", None)), "statuses": svc.ensure_statuses(project),
           "priorities": Epic.Priority.choices,
           "assignees": sorted(set(in_context.exclude(assignee="").values_list("assignee", flat=True))),
           "tag_names": sorted(set(in_context.values_list("tags__name", flat=True)) - {None}),
           "loose_tasks": _in_context(request, project, loose).exclude(status__in=("done", "canceled")).count()}
    if mode == "lista":
        by_epic = defaultdict(list)
        all_tasks = list(Task.objects.filter(epic__in=epics).select_related("project"))
        blocked = task_services.blocked_task_ids([t.pk for t in all_tasks if t.status not in task_services.CLOSED])
        for t in all_tasks:
            by_epic[t.epic_id].append(t)
        for e in epics:
            e.tree = svc.build_tree(tasks=by_epic.get(e.pk, []), blocked=blocked)
    elif mode == "kanban":
        cols = {s.pk: [] for s in ctx["statuses"]}
        for e in epics:
            cols.setdefault(e.status_id, []).append(e)
        ctx["columns"] = [{"status": s, "epics": cols.get(s.pk, [])} for s in ctx["statuses"]]
    else:
        ctx.update(_roadmap_context(request, project, epics))
    return render(request, "epics/list.html", ctx)


def roadmap(request, project_pk):
    return epic_list(request, project_pk, mode="roadmap")


# ---------- CRUD ----------
def epic_form(request, project_pk, pk=None):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk) if pk else None
    form = EpicForm(request.POST or None, instance=epic, user=request.user, project=project,
                    initial=None if epic else {"work_project": current_project(request, project)})
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        log_activity(request.user, f"{obj.code} “{obj.name}” {'atualizado' if epic else 'criado'}.", project, ref=obj)
        messages.success(request, "Salvo.")
        return redirect(obj.get_absolute_url())
    title = f"Editar {epic.code}" if epic else f"Novo {project.epic_singular.lower()}"
    return render(request, "epics/form.html", {"project": project, "form": form, "epic": epic, "form_title": title,
                                                "cancel": epic.get_absolute_url() if epic else reverse("epics:list", args=[project.pk])})


@require_POST
def epic_archive(request, project_pk, pk):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    epic.archived = not epic.archived
    epic.save(update_fields=["archived", "updated_at"])
    log_activity(request.user, f"{epic.code} “{epic.name}” {'arquivado' if epic.archived else 'restaurado'}.", project, ref=epic)
    messages.success(request, "Arquivado." if epic.archived else "Restaurado.")
    return redirect(reverse("epics:list", args=[project.pk]) if epic.archived else epic.get_absolute_url())


@require_POST
def epic_duplicate(request, project_pk, pk):
    project = _project(request, project_pk)
    copy = svc.duplicate_epic(_epic(request, project, pk), request.user)
    messages.success(request, f"Duplicado como {copy.code}.")
    return redirect(copy.get_absolute_url())


@require_POST
def epic_convert(request, project_pk, task_pk):
    project = _project(request, project_pk)
    task = get_object_or_404(Task, pk=task_pk, owner=request.user, project=project)
    try:
        epic = svc.convert_task_to_epic(task, request.user)
    except ValidationError as e:
        _fail(request, e)
        return redirect(task.get_absolute_url())
    messages.success(request, f"Tarefa convertida em {epic.code}.")
    return redirect(epic.get_absolute_url())


@require_POST
def epic_set_status(request, project_pk, pk):
    """Muda o status (Kanban/ações rápidas). Sempre devolve HX-Refresh: o resultado/erro aparece como mensagem."""
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    status = EpicStatus.objects.filter(pk=request.POST.get("status", 0), project=project).first()
    try:
        if not status:
            raise ValidationError("Status inválido.")
        svc.change_status(epic, status, request.user)
    except ValidationError as e:
        _fail(request, e)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Refresh"] = "true"
        return resp
    return _back(request, epic.get_absolute_url())


# ---------- detalhe ----------
TABS = [("visao", "Visão geral"), ("tarefas", "Tarefas"), ("dependencias", "Dependências"), ("cronograma", "Cronograma"),
        ("documentacao", "Documentação"), ("anotacoes", "Anotações"), ("atividades", "Atividades")]


def _tabs(project):
    return TABS + ([("financeiro", "Financeiro")] if project.finance_enabled else [])


def _detail_ctx(request, project, epic, **extra):
    epic = svc.annotate([epic])[0]
    others = Epic.objects.filter(project=project, owner=request.user, archived=False).exclude(pk=epic.pk)
    if epic.work_project_id:
        others = others.filter(work_project_id=epic.work_project_id)
    ctx = {"project": project, "epic": epic, "stats": epic.stats,
           "breadcrumbs": _crumbs(project, (project.epic_plural, reverse("epics:list", args=[project.pk])), (epic.code, None)),
           "targets": others, "tabs": _tabs(project), "tab_items": [(k, t, f"?aba={k}") for k, t in _tabs(project)], "unit": project.get_effort_unit_display(),
           "tree": svc.build_tree(epic), "criteria": list(epic.criteria.all())}
    ctx.update(extra)
    return ctx


def epic_detail(request, project_pk, pk):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    tab = request.GET.get("aba", "visao")
    tab = tab if tab in dict(_tabs(project)) else "visao"
    ctx = _detail_ctx(request, project, epic, tab=tab)
    ctx["statuses"] = svc.ensure_statuses(project)
    if tab == "dependencias":
        ctx["depends"] = list(epic.dependencies.filter(kind="depends").select_related("other", "other__status"))
        ctx["blocks"] = list(epic.dependents.filter(kind="depends").select_related("epic", "epic__status"))
        ctx["related"] = list(epic.dependencies.filter(kind="related").select_related("other")) + \
            list(epic.dependents.filter(kind="related").select_related("epic"))
        ctx["candidates"] = ctx["targets"]
        ctx["relations"] = task_services.RELATIONS
    elif tab == "cronograma":
        ctx["timeline"] = [t for t in Task.objects.filter(epic=epic, parent__isnull=True).exclude(status="canceled")
                           .order_by("start_date", "due_date", "position")]
        ctx["milestones"] = epic.milestones.all()
    elif tab == "anotacoes":
        ctx["notes"] = epic.notes.order_by("-updated_at")
    elif tab == "financeiro":
        from apps.finance import services as finance_services
        ctx["fin"] = finance_services.epic_finance(request.user, epic)
        ctx["cur"] = project.finance_currency
    elif tab == "atividades":
        ctx["activities"] = Activity.objects.filter(owner=request.user, ref_type="epic", ref_id=epic.pk)[:100]
    return render(request, "epics/detail.html", ctx)


# ---------- critérios ----------
@require_POST
def criterion_add(request, project_pk, pk):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    text = request.POST.get("text", "").strip()[:240]
    if text:
        EpicCriterion.objects.create(epic=epic, text=text, position=epic.criteria.count())
    return redirect(epic.get_absolute_url())


@require_POST
def criterion_toggle(request, project_pk, pk, cid):
    project = _project(request, project_pk)
    c = get_object_or_404(EpicCriterion, pk=cid, epic=_epic(request, project, pk))
    c.done = not c.done
    c.save(update_fields=["done"])
    return redirect(c.epic.get_absolute_url())


@require_POST
def criterion_delete(request, project_pk, pk, cid):
    project = _project(request, project_pk)
    get_object_or_404(EpicCriterion, pk=cid, epic=_epic(request, project, pk)).delete()
    return redirect(reverse("epics:detail", args=[project.pk, pk]))


# ---------- tarefas do épico (HTMX: devolvem o bloco #epic-tasks + indicadores) ----------
def _tasks_response(request, project, epic, **extra):
    ctx = _detail_ctx(request, project, epic, **extra)
    ctx["oob"] = True
    return render(request, "epics/_tasks_response.html", ctx)


def _task(request, project, epic, tid):
    return get_object_or_404(Task, pk=tid, owner=request.user, project=project, epic=epic)


@require_POST
def task_add(request, project_pk, pk):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    title = request.POST.get("title", "").strip()[:200]
    error = None
    parent = None
    if request.POST.get("parent", "").isdigit():
        parent = get_object_or_404(Task, pk=request.POST["parent"], owner=request.user, project=project, epic=epic)
        if not parent.can_have_subtasks:
            error = "Limite excedido: são permitidos até 2 níveis de subtarefas."
    if not title:
        error = "Informe o título da tarefa."
    if not error:
        est = request.POST.get("estimate", "").replace(",", ".")
        try:
            estimate = float(est) if est else None
        except ValueError:
            estimate = None
        sibs = Task.objects.filter(epic=epic, parent=parent).count()
        t = Task.objects.create(owner=request.user, project=project, epic=epic, parent=parent, title=title,
                                due_date=request.POST.get("due_date") or None, estimate=estimate, position=sibs,
                                work_project=parent.work_project if parent else
                                epic.work_project or current_project(request, project))
        log_activity(request.user, f"Tarefa “{t.title}” criada em {epic.code}.", project, ref=epic)
    return _tasks_response(request, project, epic, error=error)


@require_POST
def task_toggle(request, project_pk, pk, tid):
    from apps.tasks.views import _record_status
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    task = _task(request, project, epic, tid)
    new = Task.Status.TODO if task.status == Task.Status.DONE else Task.Status.DONE
    warn = None
    if new == Task.Status.DONE and not request.POST.get("force"):
        pending = task_services.pending_dependencies(task)
        if pending:
            warn = {"task": task, "pending": pending}
    if not warn:
        _record_status(request, task, new)
    return _tasks_response(request, project, epic, warn=warn)


@require_POST
def task_move(request, project_pk, pk, tid):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    task = _task(request, project, epic, tid)
    dest = None
    error = None
    if request.POST.get("epic", "").isdigit():
        dest = Epic.objects.filter(pk=request.POST["epic"], owner=request.user).first()
        if dest is None:
            error = "Épico de destino inválido."
    try:
        if not error:
            svc.move_task(task, dest, request.user)
    except ValidationError as e:
        error = " ".join(e.messages)
    return _tasks_response(request, project, epic, error=error)


@require_POST
def task_order(request, project_pk, pk, tid):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    task = _task(request, project, epic, tid)
    if request.POST.get("dir") in ("up", "down"):
        svc.reorder_task(task, request.POST["dir"])
    return _tasks_response(request, project, epic)


# ---------- dependências entre épicos ----------
@require_POST
def dep_add(request, project_pk, pk):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    other = Epic.objects.filter(pk=request.POST.get("other", 0), owner=request.user).first()
    try:
        if other is None:
            raise ValidationError("Épico inválido.")
        svc.link_epics(epic, other, request.POST.get("relation", ""))
        log_activity(request.user, f"Dependência registrada entre {epic.code} e {other.code}.", project, ref=epic)
    except ValidationError as e:
        _fail(request, e)
    return redirect(reverse("epics:detail", args=[project.pk, epic.pk]) + "?aba=dependencias")


@require_POST
def dep_remove(request, project_pk, pk, did):
    project = _project(request, project_pk)
    epic = _epic(request, project, pk)
    EpicDependency.objects.filter(Q(epic=epic) | Q(other=epic), pk=did).delete()
    return redirect(reverse("epics:detail", args=[project.pk, epic.pk]) + "?aba=dependencias")


# ---------- status personalizados ----------
def statuses(request, project_pk):
    project = _project(request, project_pk)
    form = StatusForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        s = form.save(commit=False)
        s.owner, s.project = request.user, project
        s.position = (project.epic_statuses.aggregate(m=Count("id"))["m"] or 0)
        try:
            s.validate_unique()
            s.save()
            messages.success(request, "Status criado.")
            return redirect("epics:statuses", project.pk)
        except ValidationError:
            form.add_error("name", "Já existe um status com esse nome.")
    items = list(project.epic_statuses.annotate(n=Count("epics")))
    return render(request, "epics/statuses.html", {"breadcrumbs": _crumbs(project, (project.epic_plural, reverse("epics:list", args=[project.pk])), ("Status", None)), "project": project, "form": form, "items": items})


@require_POST
def status_update(request, project_pk, sid):
    project = _project(request, project_pk)
    s = get_object_or_404(EpicStatus, pk=sid, project=project)
    name = request.POST.get("name", "").strip()[:40]
    if name and not project.epic_statuses.filter(name=name).exclude(pk=s.pk).exists():
        s.name = name
    if request.POST.get("color", "").startswith("#") and len(request.POST["color"]) == 7:
        s.color = request.POST["color"]
    s.save(update_fields=["name", "color", "updated_at"])
    return redirect("epics:statuses", project.pk)


@require_POST
def status_delete(request, project_pk, sid):
    project = _project(request, project_pk)
    s = get_object_or_404(EpicStatus, pk=sid, project=project)
    if s.epics.exists():
        messages.error(request, "Há épicos usando este status; mova-os antes de excluir.")
    elif project.epic_statuses.filter(category=s.category).count() == 1:
        messages.error(request, "Mantenha ao menos um status por categoria.")
    else:
        s.delete()
    return redirect("epics:statuses", project.pk)


# ---------- marcos ----------
def milestones(request, project_pk, mid=None):
    project = _project(request, project_pk)
    instance = get_object_or_404(Milestone, pk=mid, project=project, owner=request.user) if mid else None
    form = MilestoneForm(request.POST or None, instance=instance, user=request.user, project=project,
                         initial=None if instance else {"work_project": current_project(request, project)})
    if request.method == "POST" and form.is_valid():
        m = form.save()
        log_activity(request.user, f"Marco “{m.name}” {'atualizado' if instance else 'criado'}.", project, ref=m.epic)
        messages.success(request, "Marco salvo.")
        return redirect("epics:milestones", project.pk)
    items = _in_context(request, project, Milestone.objects.filter(project=project, owner=request.user)).select_related("epic")
    return render(request, "epics/milestones.html", {"breadcrumbs": _crumbs(project, (project.epic_plural, reverse("epics:list", args=[project.pk])), ("Marcos", None)), "project": project, "form": form, "items": items, "editing": instance})


@require_POST
def milestone_toggle(request, project_pk, mid):
    project = _project(request, project_pk)
    m = get_object_or_404(Milestone, pk=mid, project=project, owner=request.user)
    m.status = Milestone.Status.PENDING if m.status == Milestone.Status.DONE else Milestone.Status.DONE
    m.save(update_fields=["status", "updated_at"])
    if m.status == Milestone.Status.DONE:
        log_activity(request.user, f"Marco “{m.name}” alcançado.", project, ref=m.epic)
    return redirect("epics:milestones", project.pk)


@require_POST
def milestone_delete(request, project_pk, mid):
    project = _project(request, project_pk)
    get_object_or_404(Milestone, pk=mid, project=project, owner=request.user).delete()
    return redirect("epics:milestones", project.pk)


def project_widget(request, project_pk):
    """Seção "em andamento" do dashboard do projeto (carregada via HTMX)."""
    project = _project(request, project_pk)
    return render(request, "epics/_project_widget.html",
                  {"project": project, "epics": svc.project_epics_in_progress(
                      project, work_project=current_project(request, project))})
