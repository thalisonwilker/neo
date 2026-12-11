from datetime import timedelta

from django.shortcuts import render
from django.utils import timezone

from apps.analytics.services import PERIODS, compute, parse_filters
from apps.calendar_app.models import Event
from apps.core.models import Activity
from apps.goals.models import Goal
from apps.projects.models import ProjectType
from apps.tasks.models import Task


def home(request):
    u = request.user
    period, type_id = parse_filters(request)
    today = timezone.localdate()
    tasks = Task.objects.for_user(u).filter(parent__isnull=True).select_related("project", "project__type")
    if type_id:
        tasks = tasks.filter(project__type_id=type_id)
    open_tasks = tasks.exclude(status="done")
    activities = Activity.objects.for_user(u)
    if type_id:
        activities = activities.filter(project__type_id=type_id)
    events = Event.objects.for_user(u).filter(start__gte=timezone.now()).select_related("project")
    if type_id:
        events = events.filter(project__type_id=type_id)
    ctx = {
        "m": compute(u, period, type_id), "periods": PERIODS, "period": period, "type_id": type_id,
        "types": ProjectType.objects.for_user(u),
        "today_tasks": open_tasks.filter(due_date=today)[:10],
        "overdue_tasks": open_tasks.filter(due_date__lt=today)[:10],
        "inbox_count": Task.objects.for_user(u).filter(project__isnull=True, parent__isnull=True).exclude(status="done").count(),
        "events": events[:6],
        "activities": activities.select_related("project")[:8],
        "goals": Goal.objects.for_user(u).filter(status="active").prefetch_related("projects", "tasks")[:5],
    }
    return render(request, "dashboard/home.html", ctx)
