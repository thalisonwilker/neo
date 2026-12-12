from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.views.decorators.http import require_POST

from apps.core.workspace import get_workspace
from apps.workprojects.context import current_project

from .forms import MeetingForm
from .models import Meeting


def _crumbs(ws, *tail):
    return [("Workspaces", reverse("projects:list")), (ws.name, ws.get_absolute_url()),
            ("Reuniões", reverse("meetings:list", args=[ws.pk])), *tail]


def _obj(request, ws, pk):
    return get_object_or_404(Meeting, pk=pk, workspace=ws, owner=request.user)


BOARD_LIMIT = 100


def _board(request, qs):
    """Duas colunas (próximas / anteriores) com busca por texto e intervalo de datas."""
    g = request.GET
    now = timezone.now()
    show_archived = g.get("arquivadas") == "1"
    qs = qs.filter(archived=show_archived)
    if g.get("q"):
        q = g["q"]
        qs = qs.filter(Q(title__icontains=q) | Q(agenda__icontains=q) | Q(minutes__icontains=q)
                       | Q(decisions__icontains=q) | Q(location__icontains=q) | Q(participants__icontains=q))
    de, ate = parse_date(g.get("de", "")), parse_date(g.get("ate", ""))
    if de:
        qs = qs.filter(starts_at__date__gte=de)
    if ate:
        qs = qs.filter(starts_at__date__lte=ate)
    upcoming = qs.filter(starts_at__gte=now).exclude(status="canceled").order_by("starts_at")
    past = qs.filter(starts_at__lt=now).order_by("-starts_at")
    return {"upcoming": upcoming[:BOARD_LIMIT], "past": past[:BOARD_LIMIT],
            "upcoming_total": upcoming.count(), "past_total": past.count(),
            "show_archived": show_archived, "filtered": any(g.get(k) for k in ("q", "de", "ate", "arquivadas"))}


def _safe_next(request, default):
    nxt = request.POST.get("next", "")
    return nxt if nxt.startswith("/") and not nxt.startswith("//") else default


def meeting_list(request, workspace_pk):
    ws = get_workspace(request, workspace_pk)
    qs = Meeting.objects.for_user(request.user).filter(workspace=ws).select_related("work_project", "workspace")
    selected = current_project(request, ws)
    if selected:
        qs = qs.filter(work_project=selected)
    return render(request, "meetings/list.html", {"ws": ws, **_board(request, qs),
                                                  "breadcrumbs": _crumbs(ws)[:2] + [("Reuniões", None)]})


@require_POST
def meeting_archive(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    obj.archived = not obj.archived
    obj.save(update_fields=["archived", "updated_at"])
    messages.success(request, "Reunião arquivada." if obj.archived else "Reunião restaurada.")
    return redirect(_safe_next(request, reverse("meetings:list", args=[ws.pk])))


@require_POST
def meeting_reschedule(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    start = parse_datetime(request.POST.get("starts_at", ""))
    if not start:
        messages.error(request, "Informe a nova data e hora de início.")
        return redirect(_safe_next(request, reverse("meetings:list", args=[ws.pk])))
    if timezone.is_naive(start):
        start = timezone.make_aware(start)
    duration = (obj.ends_at - obj.starts_at) if obj.ends_at else None
    end = parse_datetime(request.POST.get("ends_at", "") or "")
    if end and timezone.is_naive(end):
        end = timezone.make_aware(end)
    if end and end < start:
        messages.error(request, "O fim não pode ser anterior ao início.")
        return redirect(_safe_next(request, reverse("meetings:list", args=[ws.pk])))
    obj.starts_at = start
    obj.ends_at = end or (start + duration if duration else None)
    if obj.status in ("canceled", "done") and start > timezone.now():
        obj.status = Meeting.Status.SCHEDULED
    obj.save(update_fields=["starts_at", "ends_at", "status", "updated_at"])
    messages.success(request, f"Reunião reagendada para {timezone.localtime(start):%d/%m/%Y às %H:%M}.")
    return redirect(_safe_next(request, reverse("meetings:list", args=[ws.pk])))


def meeting_detail(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    return render(request, "meetings/detail.html", {"ws": ws, "obj": obj, "breadcrumbs": _crumbs(ws, (obj.title, None))})


def meeting_form(request, workspace_pk, pk=None):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk) if pk else None
    initial = None
    if not obj:
        explicit = request.GET.get("work_project", "")
        initial = {"work_project": explicit if explicit.isdigit() else current_project(request, ws)}
    form = MeetingForm(request.POST or None, instance=obj, initial=initial, user=request.user, workspace=ws)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, "Reunião salva.")
        return redirect(saved.get_absolute_url())
    return render(request, "meetings/form.html", {"ws": ws, "form": form, "obj": obj,
                                                  "breadcrumbs": _crumbs(ws, ("Editar" if obj else "Nova reunião", None))})


@require_POST
def meeting_delete(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    _obj(request, ws, pk).delete()
    messages.success(request, "Reunião excluída.")
    return redirect("meetings:list", ws.pk)


def global_list(request):
    """Todas as reuniões do usuário (menu global)."""
    qs = Meeting.objects.for_user(request.user).select_related("workspace", "work_project")
    return render(request, "meetings/global_list.html", _board(request, qs))
