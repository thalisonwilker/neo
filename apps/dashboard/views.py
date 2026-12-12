import json
from datetime import date, timedelta

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from apps.core.models import Activity
from apps.epics import services as epic_services
from apps.finance import home as finance_home
from apps.goals.models import Goal
from apps.notes.models import Note
from apps.projects.models import Project
from apps.tasks import services as tasks_services
from apps.tasks.models import Task
from apps.tasks.views import _record_status
from apps.workprojects.context import find_project

from . import services as svc


def _focus_ctx(user):
    return {"focus": svc.focus_tasks(user), "metrics": svc.global_metrics(user),
            "projects_progress": svc.projects_in_progress(user)}


def home(request):
    u = request.user
    ctx = {
        **_focus_ctx(u),
        **svc.week_context(u),
        "productivity": svc.productivity(u, 7),
        "recent_notes": Note.objects.for_user(u).order_by("-updated_at")[:3],
        "activities": Activity.objects.for_user(u).select_related("project")[:4],
        "goals": list(Goal.objects.for_user(u).filter(status=Goal.Status.ACTIVE).prefetch_related("projects", "tasks").order_by("due_date")[:4]),
        "epics_widget": epic_services.global_widget(u),
        "fin_widget": finance_home.home_widget(u, request.GET),
    }
    return render(request, "dashboard/index.html", ctx)


@require_POST
def toggle_task(request, pk):
    """Conclui/reabre uma tarefa pelo dashboard e devolve foco + indicadores + projetos (HTMX)."""
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    new = Task.Status.TODO if task.status == Task.Status.DONE else Task.Status.DONE
    pending = tasks_services.pending_dependencies(task) if new == Task.Status.DONE else []
    if not pending:
        _record_status(request, task, new)
    resp = render(request, "dashboard/_focus_response.html", _focus_ctx(request.user))
    if pending:
        names = ", ".join(f"“{p.title}”" for p in pending[:3])
        resp["HX-Trigger"] = json.dumps({"neo:toast": f"“{task.title}” depende de tarefa(s) pendente(s): {names}."}, ensure_ascii=True)
    else:
        resp["HX-Trigger"] = "neo:tasks-changed"
    return resp


def _parse_date(value):
    try:
        return date.fromisoformat(value or "")
    except ValueError:
        return None


@require_GET
def week(request):
    """Parcial do calendário semanal (HTMX)."""
    project = None
    if request.GET.get("projeto", "").isdigit():
        project = get_object_or_404(Project, pk=request.GET["projeto"], owner=request.user)
    ctx = svc.week_context(request.user, _parse_date(request.GET.get("start")), _parse_date(request.GET.get("sel")), project)
    return render(request, "components/widgets/weekly_calendar.html", ctx)


@require_GET
def productivity(request):
    days = svc.PRODUCTIVITY_RANGES.get(request.GET.get("dias", "7"), 7)
    project = None
    if request.GET.get("projeto", "").isdigit():
        project = get_object_or_404(Project, pk=request.GET["projeto"], owner=request.user)
    work_project = find_project(request.user, project, request.GET.get("wp"))
    return JsonResponse(svc.productivity(request.user, days, project, work_project))
