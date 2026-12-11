from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.core.workspace import get_workspace
from apps.tasks.models import Task

from .forms import WorkProjectForm
from .models import WorkProject


def _crumbs(ws, *tail):
    return [("Workspaces", reverse("projects:list")), (ws.name, ws.get_absolute_url()),
            ("Projetos", reverse("workprojects:list", args=[ws.pk])), *tail]


def _obj(request, ws, pk):
    return get_object_or_404(WorkProject, pk=pk, workspace=ws, owner=request.user)


def project_list(request, workspace_pk):
    ws = get_workspace(request, workspace_pk)
    qs = WorkProject.objects.for_user(request.user).filter(workspace=ws)
    status = request.GET.get("status", "")
    if request.GET.get("arquivados") == "1":
        qs = qs.filter(archived=True)
    else:
        qs = qs.filter(archived=False)
        if status in WorkProject.Status.values:
            qs = qs.filter(status=status)
        elif request.GET.get("grupo") == "inativos":
            qs = qs.filter(status__in=("planned", "paused"))
        elif request.GET.get("grupo") == "encerrados":
            qs = qs.filter(status__in=("done", "canceled"))
        else:
            qs = qs.exclude(status__in=("done", "canceled"))
    if request.GET.get("q"):
        qs = qs.filter(name__icontains=request.GET["q"])
    return render(request, "workprojects/list.html", {
        "ws": ws, "items": qs, "statuses": WorkProject.Status.choices, "breadcrumbs": _crumbs(ws)[:2] + [("Projetos", None)]})


def project_detail(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    tasks = obj.tasks.filter(parent__isnull=True).select_related("project").order_by("status", "due_date")
    return render(request, "workprojects/detail.html", {
        "ws": ws, "obj": obj, "tasks": tasks, "meetings": obj.meetings.all()[:5],
        "breadcrumbs": _crumbs(ws, (obj.name, None))})


def project_form(request, workspace_pk, pk=None):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk) if pk else None
    form = WorkProjectForm(request.POST or None, instance=obj, user=request.user, workspace=ws)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, "Projeto salvo.")
        return redirect(saved.get_absolute_url())
    return render(request, "workprojects/form.html", {
        "ws": ws, "form": form, "obj": obj, "breadcrumbs": _crumbs(ws, ("Editar" if obj else "Novo projeto", None))})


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
