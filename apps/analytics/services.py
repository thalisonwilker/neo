from collections import OrderedDict
from datetime import timedelta

from django.db.models import Count, F, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.projects.models import Project
from apps.tasks.models import Task

PERIODS = OrderedDict([("7", "7 dias"), ("30", "30 dias"), ("90", "90 dias"), ("365", "12 meses")])


def parse_filters(request):
    period = request.GET.get("periodo", "30")
    if period not in PERIODS:
        period = "30"
    tipo = request.GET.get("tipo", "")
    return period, int(tipo) if tipo.isdigit() else None


def _task_qs(user, type_id):
    qs = Task.objects.for_user(user)
    return qs.filter(project__type_id=type_id) if type_id else qs


def compute(user, period="30", type_id=None):
    today = timezone.localdate()
    since = today - timedelta(days=int(period) - 1)
    tasks = _task_qs(user, type_id)

    completed = tasks.filter(completed_at__date__gte=since, completed_at__date__lte=today)
    completed_n = completed.count()
    due_in_period = tasks.filter(due_date__range=(since, today))
    due_total = due_in_period.count()
    due_done = due_in_period.filter(status="done").count()
    overdue = tasks.filter(due_date__lt=today).exclude(status__in=("done", "canceled"))

    with_deadline = completed.filter(due_date__isnull=False)
    wd_total = with_deadline.count()
    on_time = with_deadline.filter(completed_at__date__lte=F("due_date")).count()

    # por área (tipo de projeto) — tarefas abertas
    by_area = list(tasks.exclude(status__in=("done", "canceled")).values(name=F("project__type__name"), color=F("project__type__color"))
                   .annotate(total=Count("id")).order_by("-total"))
    for row in by_area:
        row["name"] = row["name"] or "Caixa de entrada"
        row["color"] = row["color"] or "#adb5bd"

    # produtividade diária (últimos 14 dias) e mensal (últimos 6 meses)
    daily_map = {r["d"]: r["n"] for r in tasks.filter(completed_at__date__gte=today - timedelta(days=13))
                 .annotate(d=TruncDate("completed_at")).values("d").annotate(n=Count("id"))}
    daily = [{"label": (today - timedelta(days=i)).strftime("%d/%m"), "value": daily_map.get(today - timedelta(days=i), 0)}
             for i in range(13, -1, -1)]
    weekly = []
    for w in range(7, -1, -1):
        end = today - timedelta(days=7 * w)
        start = end - timedelta(days=6)
        weekly.append({"label": start.strftime("%d/%m"),
                       "value": tasks.filter(completed_at__date__range=(start, end)).count()})
    monthly = []
    y, m = today.year, today.month
    months = []
    for _ in range(6):
        months.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    for y, m in reversed(months):
        monthly.append({"label": f"{m:02d}/{y}", "value": tasks.filter(completed_at__year=y, completed_at__month=m).count()})

    projects = Project.objects.for_user(user)
    if type_id:
        projects = projects.filter(type_id=type_id)
    active = projects.filter(status__in=["active", "planned", "paused"]).select_related("type")
    project_progress = sorted(({"id": p.pk, "name": p.name, "progress": p.progress, "color": p.type.color} for p in active),
                              key=lambda x: -x["progress"])[:8]

    return {
        "since": since, "today": today, "period": period,
        "completed": completed_n,
        "completion_rate": round(due_done * 100 / due_total) if due_total else 0,
        "due_total": due_total, "due_done": due_done,
        "overdue": overdue.count(),
        "on_time_rate": round(on_time * 100 / wd_total) if wd_total else 0,
        "by_area": by_area, "daily": daily, "weekly": weekly, "monthly": monthly,
        "project_progress": project_progress,
        "projects_active": projects.filter(status="active").count(),
        "projects_done": projects.filter(status="done").count(),
    }
