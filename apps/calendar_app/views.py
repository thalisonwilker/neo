from datetime import datetime, timedelta

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.generic import CreateView, DeleteView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.epics.models import Epic, Milestone
from apps.projects.models import Project
from apps.tasks.models import Task
from apps.workprojects.context import find_project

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
    selected = find_project(u, Project.objects.for_user(u).filter(pk=pid).first(), request.GET.get("wp")) if pid else None
    if pid:
        events = events.filter(project_id=pid)
    if selected:
        events = events.filter(work_project=selected)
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
    if selected:
        task_qs = task_qs.filter(work_project=selected)
    for t in task_qs:
        done = t.status == "done"
        out.append({"id": f"t{t.pk}", "title": ("✓ " if done else "") + t.title, "start": t.due_date.isoformat(),
                    "allDay": True, "url": t.get_absolute_url(),
                    "_state": "done" if done else ("late" if t.is_overdue else "open")})
    proj_qs = Project.objects.for_user(u).filter(due_date__range=(sd, ed)).exclude(status="archived").select_related("type")
    if pid:
        proj_qs = proj_qs.filter(pk=pid)
    if selected:  # no projeto, o prazo que importa é o dele, não o do workspace
        proj_qs = proj_qs.none()
        if selected.due_date and sd <= selected.due_date <= ed:
            out.append({"id": f"p-wp{selected.pk}", "title": f"Prazo: {selected.name}", "start": selected.due_date.isoformat(),
                        "allDay": True, "url": selected.get_absolute_url()})
    for p in proj_qs:
        out.append({"id": f"p{p.pk}", "title": f"Prazo: {p.name}", "start": p.due_date.isoformat(), "allDay": True,
                    "url": p.get_absolute_url(), "color": p.type.color})
    # épicos (roxo) e marcos (âmbar), só de projetos com o módulo habilitado
    epic_qs = Epic.objects.for_user(u).filter(due_date__range=(sd, ed), archived=False, project__epics_enabled=True) \
        .select_related("project", "status")
    ms_qs = Milestone.objects.for_user(u).filter(due_date__range=(sd, ed), project__epics_enabled=True)
    if pid:
        epic_qs, ms_qs = epic_qs.filter(project_id=pid), ms_qs.filter(project_id=pid)
    if selected:
        epic_qs, ms_qs = epic_qs.filter(work_project=selected), ms_qs.filter(work_project=selected)
    for e in epic_qs:
        out.append({"id": f"x{e.pk}", "title": f"▣ {e.code} {e.name}", "start": e.due_date.isoformat(), "allDay": True,
                    "url": e.get_absolute_url(), "color": "#6B7280" if e.status.is_closed else e.color})
    for m in ms_qs:
        out.append({"id": f"m{m.pk}", "title": f"◆ {m.name}", "start": m.due_date.isoformat(), "allDay": True,
                    "url": reverse("epics:milestones", args=[m.project_id]),
                    "color": "#10B981" if m.status == "done" else "#F59E0B"})
    out.extend(_finance_events(u, sd, ed, pid, selected))
    out.extend(_meeting_events(u, start, end, pid, selected))
    kinds = {"e": "event", "t": "task", "p": "workspace", "x": "epic", "m": "milestone", "f": "finance", "r": "meeting"}
    for item in out:
        item["extendedProps"] = {"kind": kinds.get(item["id"][0], "event")}
        item.pop("color", None)
        if "_state" in item:
            item["extendedProps"]["state"] = item.pop("_state")
    return JsonResponse(out, safe=False)


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def _done(message_trigger="neo:calendar-changed", toast=""):
    import json
    from django.http import HttpResponse
    trig = {message_trigger: True}
    if toast:
        trig["neo:toast"] = toast
    return HttpResponse(status=204, headers={"HX-Trigger": json.dumps(trig, ensure_ascii=True)})


class _EventModalMixin(OwnedFormMixin):
    """Formulário de evento: página inteira ou modal (HTMX), com workspace fixo quando há contexto."""
    model = Event
    form_class = EventForm
    success_url = reverse_lazy("calendar:index")

    def get_workspace(self):
        g = self.request.GET
        if g.get("projeto", "").isdigit():
            return get_object_or_404(Project, owner=self.request.user, pk=g["projeto"])
        return getattr(getattr(self, "object", None), "project", None) if self.request.method != "GET" or "pk" in self.kwargs else None

    def get_form_kwargs(self):
        kw = super().get_form_kwargs()
        kw["workspace"] = self.get_workspace()
        return kw

    def get_template_names(self):
        return ["calendar/_event_modal.html"] if _is_htmx(self.request) else ["calendar/event_form.html"]

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["workspace"] = self.get_workspace()
        ctx["query"] = f"?projeto={ctx['workspace'].pk}" if ctx["workspace"] else ""
        return ctx

    def form_valid(self, form):
        resp = super().form_valid(form)
        return _done(toast=self.success_message) if _is_htmx(self.request) else resp


class EventCreate(_EventModalMixin, CreateView):
    success_message = "Evento criado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Compromisso “{self.object.title}” cadastrado.", self.object.project)
        return resp

    def get_initial(self):
        g = self.request.GET
        init = {}
        if g.get("data"):
            d = g["data"][:10]
            init.update({"start": f"{d}T09:00", "end": f"{d}T10:00"})
        if g.get("projeto", "").isdigit():
            init["project"] = g["projeto"]
            if g.get("work_project", "").isdigit():
                init["work_project"] = g["work_project"]
        return init


class EventUpdate(OwnedQuerysetMixin, _EventModalMixin, UpdateView):
    success_message = "Evento atualizado."


class EventDelete(OwnedQuerysetMixin, DeleteView):
    model = Event
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("calendar:index")

    def form_valid(self, form):
        resp = super().form_valid(form)
        if _is_htmx(self.request):
            return _done(toast="Evento excluído.")
        messages.success(self.request, "Evento excluído.")
        return resp


def _finance_events(user, start, end, project_id, work_project=None):
    """Vencimentos financeiros em aberto: contas a pagar (vermelho) e a receber (verde)."""
    from apps.finance import services as fin
    from apps.finance.templatetags.finance_tags import brl
    qs = fin.open_transactions(user).filter(due_date__range=(start, end), project__finance_enabled=True, kind__in=("income", "expense")) \
        .select_related("project")
    if project_id:
        qs = qs.filter(project_id=project_id)
    if work_project:
        qs = qs.filter(work_project=work_project)
    out = []
    for t in qs:
        inflow = t.kind == "income"
        out.append({"id": f"f{t.pk}", "title": f"{'↓' if inflow else '↑'} {brl(t.remaining, t.currency)} · {t.title}", "start": t.due_date.isoformat(),
                    "allDay": True, "url": t.get_absolute_url(), "_state": "in" if inflow else "out",
                    "classNames": ["fin-event"]})
    return out


def _meeting_events(user, start, end, project_id, work_project=None):
    """Reuniões não canceladas no período (cor roxa)."""
    from apps.meetings.models import Meeting
    qs = Meeting.objects.for_user(user).filter(starts_at__range=(start, end)).exclude(status="canceled")
    if project_id:
        qs = qs.filter(workspace_id=project_id)
    if work_project:
        qs = qs.filter(work_project=work_project)
    return [{"id": f"r{m.pk}", "title": f"👥 {m.title}", "start": m.starts_at.isoformat(),
             "end": m.ends_at.isoformat() if m.ends_at else None, "url": m.get_absolute_url(), "color": "#A78BFA"}
            for m in qs]
