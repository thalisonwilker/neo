"""Consultas do dashboard (global e de projeto). Tudo filtrado por usuário; sem N+1."""
from datetime import datetime, timedelta

from django.db.models import Count, Min, Q
from django.urls import reverse
from django.utils import timezone

from apps.calendar_app.models import Event
from apps.projects.models import Project
from apps.tasks.models import Task

WEEKDAYS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MONTHS = ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
PRODUCTIVITY_RANGES = {"7": 7, "14": 14, "15": 15, "30": 30}


def _tasks(user, project=None):
    qs = Task.objects.for_user(user).exclude(status="canceled")  # subtarefas contam como tarefas
    return qs.filter(project=project) if project else qs


def _delta(now, before, unit, inverse=False):
    """Comparação textual; None quando não há base de comparação. `inverse`: queda é boa (ex.: atrasadas)."""
    if not before:
        return None
    diff = now - before
    direction = "up" if diff > 0 else "down" if diff < 0 else "flat"
    good = direction == ("down" if inverse else "up")
    return {"value": diff, "text": f"{diff:+d} {unit}", "direction": direction, "good": good, "bad": direction not in ("flat",) and not good}


def _pct(now, before, unit):
    if not before:
        return None
    pct = round((now - before) * 100 / before)
    direction = "up" if pct > 0 else "down" if pct < 0 else "flat"
    return {"value": pct, "text": f"{pct:+d}% {unit}", "direction": direction, "good": direction == "up", "bad": direction == "down"}


def global_metrics(user):
    today = timezone.localdate()
    tasks = _tasks(user)
    projects = Project.objects.for_user(user)
    active = projects.filter(status="active")
    month_start = today.replace(day=1)
    new_this_month = active.filter(created_at__date__gte=month_start).count()

    due_today = tasks.filter(due_date=today).count()
    due_yesterday = tasks.filter(due_date=today - timedelta(days=1)).count()

    def overdue_at(day):  # atrasadas "naquele dia": prazo anterior e ainda não concluídas até então
        return tasks.filter(due_date__lt=day).filter(Q(completed_at__isnull=True) | Q(completed_at__date__gte=day)).count()
    overdue_now = tasks.filter(due_date__lt=today).exclude(status__in=("done", "canceled")).count()
    overdue_before = overdue_at(today - timedelta(days=7))

    week_start = today - timedelta(days=6)
    done_week = tasks.filter(completed_at__date__range=(week_start, today)).count()
    done_prev = tasks.filter(completed_at__date__range=(week_start - timedelta(days=7), week_start - timedelta(days=1))).count()

    return [
        {"key": "projects", "label": "Projetos ativos", "value": active.count(), "icon": "folder", "tone": "blue",
         "url": reverse("projects:list") + "?status=active",
         "compare": {"text": f"+{new_this_month} este mês", "direction": "up", "good": True} if new_this_month else None},
        {"key": "today", "label": "Tarefas para hoje", "value": due_today, "icon": "list-check", "tone": "purple",
         "url": reverse("tasks:list") + "?prazo=hoje", "compare": _delta(due_today, due_yesterday, "vs. ontem")},
        {"key": "overdue", "label": "Tarefas atrasadas", "value": overdue_now, "icon": "clock-exclamation", "tone": "red",
         "url": reverse("tasks:list") + "?prazo=atrasadas",
         "compare": _delta(overdue_now, overdue_before, "vs. semana", inverse=True)},
        {"key": "done", "label": "Concluídas na semana", "value": done_week, "icon": "circle-check", "tone": "green",
         "url": reverse("tasks:list") + "?status=done", "compare": _pct(done_week, done_prev, "vs. semana ant.")},
    ]


def focus_tasks(user, limit=4):
    """Prioridades do dia: abertas vencidas/de hoje ou de alta prioridade próximas, mais as concluídas hoje."""
    today = timezone.localdate()
    base = _tasks(user).select_related("project", "project__type")
    open_q = base.exclude(status__in=("done", "canceled")).filter(
        Q(due_date__lte=today) | Q(priority__gte=3, due_date__isnull=True) |
        Q(priority__gte=3, due_date__lte=today + timedelta(days=7)))
    opened = list(open_q.order_by("-priority", "due_date", "id")[:limit])
    done = list(base.filter(status="done", completed_at__date=today).order_by("-completed_at")[:2])
    return opened + done


def projects_in_progress(user, limit=5):
    today = timezone.localdate()
    qs = (Project.objects.for_user(user).filter(status="active").select_related("type")
          .annotate(total_tasks=Count("tasks", filter=~Q(tasks__status="canceled")),
                    done_tasks=Count("tasks", filter=Q(tasks__status="done")),
                    next_task_due=Min("tasks__due_date", filter=~Q(tasks__status__in=("done", "canceled"))))
          .order_by("-priority", "due_date", "-created_at")[:limit])
    rows = list(qs)
    for p in rows:
        p.pct = round(p.done_tasks * 100 / p.total_tasks) if p.total_tasks else 0
        p.next_due = p.next_task_due or p.due_date
    return rows


# ---------- semana ----------
def monday_of(day):
    return day - timedelta(days=day.weekday())


def week_context(user, start=None, selected=None, project=None):
    today = timezone.localdate()
    start = monday_of(start or today)
    end = start + timedelta(days=7)
    tz = timezone.get_current_timezone()
    lo = timezone.make_aware(datetime.combine(start, datetime.min.time()), tz)
    hi = timezone.make_aware(datetime.combine(end, datetime.min.time()), tz)
    qs = Event.objects.for_user(user).filter(start__gte=lo, start__lt=hi).select_related("project", "project__type")
    if project:
        qs = qs.filter(project=project)
    by_day = {}
    for e in qs.order_by("start"):
        by_day.setdefault(timezone.localtime(e.start).date(), []).append(e)
    if selected is None or not (start <= selected < end):
        selected = today if start <= today < end else start
    days = []
    for i in range(7):
        d = start + timedelta(days=i)
        evs = by_day.get(d, [])
        days.append({"date": d, "label": WEEKDAYS[i], "is_today": d == today, "is_selected": d == selected,
                     "dots": [(e.project.type.color if e.project_id else "#3B82F6") for e in evs[:3]]})
    for e in by_day.get(selected, []):
        e.local_start = timezone.localtime(e.start)
        e.local_end = timezone.localtime(e.end) if e.end else None
    last = start + timedelta(days=6)
    label = (f"{start.day} – {last.day} {MONTHS[last.month - 1].rstrip('.')}. {last.year}"
             if start.month == last.month else
             f"{start.day} {MONTHS[start.month - 1]} – {last.day} {MONTHS[last.month - 1]} {last.year}")
    return {"week_days": days, "week_label": label, "week_prev": start - timedelta(days=7), "week_next": start + timedelta(days=7),
            "week_start": start, "selected": selected, "selected_is_today": selected == today,
            "day_events": by_day.get(selected, []), "week_project": project}


# ---------- produtividade ----------
def productivity(user, days=7, project=None, work_project=None):
    today = timezone.localdate()
    since = today - timedelta(days=days - 1)
    qs = _tasks(user, project).filter(completed_at__date__range=(since, today))
    if work_project:
        qs = qs.filter(work_project=work_project)
    counts = {}
    for dt in qs.values_list("completed_at", flat=True):
        d = timezone.localtime(dt).date()
        counts[d] = counts.get(d, 0) + 1
    series = []
    for i in range(days):
        d = since + timedelta(days=i)
        series.append({"label": WEEKDAYS[d.weekday()] if days <= 7 else d.strftime("%d/%m"),
                       "date": d.strftime("%d/%m/%Y"), "value": counts.get(d, 0)})
    return {"labels": [s["label"] for s in series], "dates": [s["date"] for s in series],
            "values": [s["value"] for s in series], "total": sum(s["value"] for s in series)}
