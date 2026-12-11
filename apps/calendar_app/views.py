from datetime import datetime, timedelta

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.generic import CreateView, DeleteView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.epics.models import Epic, Milestone
from apps.projects.models import Project
from apps.tasks.models import Task

from .forms import EventForm
from .models import Event


def index(request):
    return render(request, "calendar/index.html")


def _parse(value, default):
    dt = parse_datetime(value or "")
    return dt or default


def feed(request):
    """Eventos para o FullCalendar: eventos próprios, tarefas com prazo e prazos de projetos."""
    now = timezone.now()
    start = _parse(request.GET.get("start"), now - timedelta(days=45))
    end = _parse(request.GET.get("end"), now + timedelta(days=45))
    u = request.user
    pid = request.GET.get("projeto") if request.GET.get("projeto", "").isdigit() else None
    out = []
    events = Event.objects.for_user(u).filter(start__lt=end).filter(start__gte=start - timedelta(days=60))
    if pid:
        events = events.filter(project_id=pid)
    for e in events:
        if (e.end or e.start) < start:
            continue
        out.append({"id": f"e{e.pk}", "title": e.title, "start": e.start.isoformat(),
                    "end": e.end.isoformat() if e.end else None, "allDay": e.all_day,
                    "url": reverse("calendar:update", args=[e.pk]), "color": "#4263eb"})
    sd, ed = timezone.localtime(start).date(), timezone.localtime(end).date()
    task_qs = Task.objects.for_user(u).filter(due_date__range=(sd, ed))
    if pid:
        task_qs = task_qs.filter(project_id=pid)
    for t in task_qs:
        done = t.status == "done"
        out.append({"id": f"t{t.pk}", "title": ("✓ " if done else "") + t.title, "start": t.due_date.isoformat(),
                    "allDay": True, "url": t.get_absolute_url(),
                    "color": "#adb5bd" if done else ("#d63939" if t.is_overdue else "#2fb344")})
    proj_qs = Project.objects.for_user(u).filter(due_date__range=(sd, ed)).exclude(status="archived").select_related("type")
    if pid:
        proj_qs = proj_qs.filter(pk=pid)
    for p in proj_qs:
        out.append({"id": f"p{p.pk}", "title": f"Prazo: {p.name}", "start": p.due_date.isoformat(), "allDay": True,
                    "url": p.get_absolute_url(), "color": p.type.color})
    # épicos (roxo) e marcos (âmbar), só de projetos com o módulo habilitado
    epic_qs = Epic.objects.for_user(u).filter(due_date__range=(sd, ed), archived=False, project__epics_enabled=True) \
        .select_related("project", "status")
    ms_qs = Milestone.objects.for_user(u).filter(due_date__range=(sd, ed), project__epics_enabled=True)
    if pid:
        epic_qs, ms_qs = epic_qs.filter(project_id=pid), ms_qs.filter(project_id=pid)
    for e in epic_qs:
        out.append({"id": f"x{e.pk}", "title": f"▣ {e.code} {e.name}", "start": e.due_date.isoformat(), "allDay": True,
                    "url": e.get_absolute_url(), "color": "#6B7280" if e.status.is_closed else e.color})
    for m in ms_qs:
        out.append({"id": f"m{m.pk}", "title": f"◆ {m.name}", "start": m.due_date.isoformat(), "allDay": True,
                    "url": reverse("epics:milestones", args=[m.project_id]),
                    "color": "#10B981" if m.status == "done" else "#F59E0B"})
    out.extend(_finance_events(u, sd, ed, pid))
    out.extend(_meeting_events(u, start, end, pid))
    return JsonResponse(out, safe=False)


class EventCreate(OwnedFormMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = "calendar/event_form.html"
    success_url = reverse_lazy("calendar:index")
    success_message = "Evento criado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Compromisso “{self.object.title}” cadastrado.", self.object.project)
        return resp

    def get_initial(self):
        d = self.request.GET.get("data")
        return {"start": f"{d}T09:00", "end": f"{d}T10:00"} if d else {}


class EventUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = "calendar/event_form.html"
    success_url = reverse_lazy("calendar:index")
    success_message = "Evento atualizado."


class EventDelete(OwnedQuerysetMixin, DeleteView):
    model = Event
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("calendar:index")

    def form_valid(self, form):
        messages.success(self.request, "Evento excluído.")
        return super().form_valid(form)


def _finance_events(user, start, end, project_id):
    """Vencimentos financeiros em aberto: contas a pagar (vermelho) e a receber (verde)."""
    from apps.finance import services as fin
    from apps.finance.templatetags.finance_tags import brl
    qs = fin.open_transactions(user).filter(due_date__range=(start, end), project__finance_enabled=True, kind__in=("income", "expense")) \
        .select_related("project")
    if project_id:
        qs = qs.filter(project_id=project_id)
    out = []
    for t in qs:
        inflow = t.kind == "income"
        out.append({"id": f"f{t.pk}", "title": f"{'↓' if inflow else '↑'} {brl(t.remaining, t.currency)} · {t.title}", "start": t.due_date.isoformat(),
                    "allDay": True, "url": t.get_absolute_url(), "color": "#10B981" if inflow else "#EF4444",
                    "classNames": ["fin-event"]})
    return out


def _meeting_events(user, start, end, project_id):
    """Reuniões não canceladas no período (cor roxa)."""
    from apps.meetings.models import Meeting
    qs = Meeting.objects.for_user(user).filter(starts_at__range=(start, end)).exclude(status="canceled")
    if project_id:
        qs = qs.filter(workspace_id=project_id)
    return [{"id": f"m{m.pk}", "title": f"👥 {m.title}", "start": m.starts_at.isoformat(),
             "end": m.ends_at.isoformat() if m.ends_at else None, "url": m.get_absolute_url(), "color": "#A78BFA"}
            for m in qs]
