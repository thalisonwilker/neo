from django.contrib import messages
from django.db import transaction
from django.db.models import Case, Count, F, Q, Value, When
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.core.workspace import get_workspace
from apps.finance.services import project_finance
from apps.tasks.models import Task

from .context import INACTIVE_STATUSES, switch_url
from .forms import QuickProjectForm, WorkProjectForm, item_formsets
from .models import WorkProject


def _crumbs(ws, *tail):
    return [("Workspaces", reverse("projects:list")), (ws.name, ws.get_absolute_url()),
            ("Projetos", reverse("workprojects:list", args=[ws.pk])), *tail]


def _obj(request, ws, pk):
    return get_object_or_404(WorkProject, pk=pk, workspace=ws, owner=request.user)


# Abas da listagem: (chave, rótulo, query string, filtro). Os mesmos grupos dos cards do dashboard do workspace.
GROUPS = [
    ("abertos", "Em aberto", "", Q(archived=False) & ~Q(status__in=("done", "canceled"))),
    ("inativos", "Inativos", "?grupo=inativos", Q(archived=False, status__in=INACTIVE_STATUSES)),
    ("encerrados", "Encerrados", "?grupo=encerrados", Q(archived=False, status__in=("done", "canceled"))),
    ("arquivados", "Arquivados", "?arquivados=1", Q(archived=True)),
]
SORTS = {
    "recentes": ("Mais recentes", ("-created_at",)),
    "prazo": ("Prazo mais próximo", (F("due_date").asc(nulls_last=True), "name")),
    "prioridade": ("Maior prioridade", ("-priority", "name")),
    "nome": ("Nome (A–Z)", ("name",)),
}


def project_list(request, workspace_pk):
    ws = get_workspace(request, workspace_pk)
    base = WorkProject.objects.for_user(request.user).filter(workspace=ws)
    g = request.GET
    status = g.get("status", "") if g.get("status") in WorkProject.Status.values else ""
    if g.get("arquivados") == "1":
        current, status = "arquivados", ""
    elif status:
        current = "encerrados" if status in ("done", "canceled") else "abertos"
    else:
        current = g.get("grupo") if g.get("grupo") in ("inativos", "encerrados") else "abertos"
    qs = base.filter(archived=False, status=status) if status else base.filter(
        next(f for key, _, _, f in GROUPS if key == current))
    query = g.get("q", "").strip()
    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(summary__icontains=query) | Q(description__icontains=query))
    sort = g.get("ordem") if g.get("ordem") in SORTS else "recentes"
    live = ~Q(tasks__status="canceled")
    items = list(qs.annotate(task_total=Count("tasks", filter=live),
                             task_done=Count("tasks", filter=live & Q(tasks__status="done")))
                 .order_by("-favorite", *SORTS[sort][1]))
    for p in items:
        if p.task_total:
            p.pct = round(p.task_done * 100 / p.task_total)
        else:
            p.pct = 100 if p.status == WorkProject.Status.DONE else 0

    counts = base.aggregate(total=Count("pk"), **{key: Count("pk", filter=f) for key, _, _, f in GROUPS})
    url = reverse("workprojects:list", args=[ws.pk])
    return render(request, "workprojects/list.html", {
        "ws": ws, "items": items, "has_projects": bool(counts["total"]), "current": current,
        "tabs": [(key, f"{label} ({counts[key]})", url + qstring) for key, label, qstring, _ in GROUPS],
        "status_label": WorkProject.Status(status).label if status else "", "status": status,
        "q": query, "sort": sort, "sorts": [(key, label) for key, (label, _) in SORTS.items()],
        "breadcrumbs": _crumbs(ws)[:2] + [("Projetos", None)]})


def _due_hint(obj):
    """Texto de prazo relativo a hoje; vazio sem prazo ou com o projeto encerrado."""
    if not obj.due_date or obj.ongoing or obj.status in WorkProject.CLOSED_STATUSES:
        return ""
    days = (obj.due_date - timezone.localdate()).days
    if days == 0:
        return "Vence hoje"
    n = f"{abs(days)} dia{'s' if abs(days) > 1 else ''}"
    return f"Atrasado há {n}" if days < 0 else f"Falta{'m' if days > 1 else ''} {n}"


def project_detail(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    closed = Case(When(status__in=("done", "canceled"), then=Value(1)), default=Value(0))
    tasks = (obj.tasks.filter(parent__isnull=True).select_related("project")
             .order_by(closed, F("due_date").asc(nulls_last=True), "-created_at"))
    live = obj.tasks.exclude(status="canceled")
    upcoming = (live.exclude(status="done").filter(due_date__gte=timezone.localdate())
                .order_by("due_date", "-priority")[:5])
    finance = project_finance(request.user, obj)
    return render(request, "workprojects/detail.html", {
        "budget_panel": finance, "show_budget": obj.budget_initial is not None or obj.budget_max is not None
        or (ws.finance_enabled and finance["has_entries"]),
        "upcoming": upcoming, "tags": obj.tags.all(), "repositories": obj.repositories.all(),
        "domains": obj.domains.all(), "resources": obj.resources.all(),
        "ws": ws, "obj": obj, "tasks": tasks, "meetings": obj.meetings.filter(archived=False).order_by("-starts_at")[:5],
        "task_total": live.count(), "task_done": live.filter(status="done").count(), "pct": obj.progress,
        "due_hint": _due_hint(obj), "statuses": WorkProject.Status.choices,
        "breadcrumbs": _crumbs(ws, (obj.name, None))})


@require_POST
def project_status(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    status = request.POST.get("status")
    if status not in WorkProject.Status.values:
        return HttpResponseBadRequest()
    obj.status = status
    obj.save(update_fields=["status", "updated_at"])
    messages.success(request, f"Status alterado para {obj.get_status_display()}.")
    return redirect(obj.get_absolute_url())


# Passos do cadastro: (âncora, rótulo)
STEPS = [("identificacao", "Identificação"), ("planejamento", "Planejamento"), ("desenvolvimento", "Desenvolvimento"),
         ("ambiente", "Ambiente"), ("gestao", "Gestão")]


def project_form(request, workspace_pk, pk=None):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk) if pk else None
    form = WorkProjectForm(request.POST or None, instance=obj, user=request.user, workspace=ws)
    formsets = item_formsets(request.POST or None, form.instance, request.user)
    # lista, e não gerador: todos os blocos precisam mostrar seus erros de uma vez
    if request.method == "POST" and all([form.is_valid(), *[f.is_valid() for f in formsets.values() if f.is_bound]]):
        with transaction.atomic():
            saved = form.save()
            for formset in formsets.values():
                if formset.is_bound:
                    formset.instance = saved
                    formset.save()
        messages.success(request, "Projeto salvo.")
        return redirect(saved.get_absolute_url())
    return render(request, "workprojects/form.html", {
        "ws": ws, "form": form, "obj": obj, "steps": STEPS, **formsets,
        # Editando, o registro em memória pode ter dados inválidos do POST: o link usa só as chaves.
        "back": reverse("workprojects:detail", args=[ws.pk, pk]) if pk else reverse("workprojects:list", args=[ws.pk]),
        "breadcrumbs": _crumbs(ws, ("Configurações" if obj else "Novo projeto", None))})


def project_quick(request, workspace_pk):
    """Criação rápida (modal do cabeçalho): salva e volta para a página atual já no novo projeto."""
    ws = get_workspace(request, workspace_pk)
    target = request.POST.get("next") or request.GET.get("next", "")
    if not (target.startswith("/") and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()})):
        target = ws.get_absolute_url()
    htmx = request.headers.get("HX-Request") == "true"
    form = QuickProjectForm(request.POST or None, user=request.user, workspace=ws)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, f"Projeto “{saved.name}” criado.")
        url = switch_url(ws, target, saved.pk)
        return HttpResponse(status=204, headers={"HX-Redirect": url}) if htmx else redirect(url)
    if not htmx:
        return redirect("workprojects:create", ws.pk)
    return render(request, "workprojects/_quick_form.html", {"ws": ws, "form": form, "next": target})


def project_objectives(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    return render(request, "workprojects/objectives.html", {
        "ws": ws, "obj": obj, "breadcrumbs": _crumbs(ws, (obj.name, obj.get_absolute_url()), ("Objetivos e escopo", None))})


@require_POST
def project_favorite(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    obj.favorite = not obj.favorite
    obj.save(update_fields=["favorite", "updated_at"])
    messages.success(request, "Projeto marcado como favorito." if obj.favorite else "Projeto removido dos favoritos.")
    return redirect(obj.get_absolute_url())


@require_POST
def project_delete(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    Task.objects.filter(work_project=obj).update(work_project=None)
    obj.delete()
    messages.success(request, "Projeto excluído (as tarefas foram mantidas no workspace).")
    return redirect("workprojects:list", ws.pk)


@require_POST
def project_archive(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    obj.archived = not obj.archived
    obj.save(update_fields=["archived", "updated_at"])
    messages.success(request, "Projeto arquivado." if obj.archived else "Projeto restaurado.")
    return redirect("workprojects:list", ws.pk)
