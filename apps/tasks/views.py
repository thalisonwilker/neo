from datetime import timedelta

from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.projects.models import Project, ProjectType

from .forms import ChecklistForm, TaskForm
from .models import ChecklistItem, Task


def filter_tasks(request, qs):
    g = request.GET
    today = timezone.localdate()
    if g.get("projeto") == "inbox":
        qs = qs.filter(project__isnull=True, parent__isnull=True)
    elif g.get("projeto", "").isdigit():
        qs = qs.filter(project_id=g["projeto"])
    if g.get("tipo", "").isdigit():
        qs = qs.filter(project__type_id=g["tipo"])
    if g.get("prioridade", "").isdigit():
        qs = qs.filter(priority=g["prioridade"])
    if g.get("status") in Task.Status.values:
        qs = qs.filter(status=g["status"])
    prazo = g.get("prazo")
    if prazo == "hoje":
        qs = qs.filter(due_date=today)
    elif prazo == "atrasadas":
        qs = qs.filter(due_date__lt=today).exclude(status="done")
    elif prazo == "semana":
        qs = qs.filter(due_date__range=(today, today + timedelta(days=7)))
    elif prazo == "sem":
        qs = qs.filter(due_date__isnull=True)
    if g.get("q"):
        qs = qs.filter(Q(title__icontains=g["q"]) | Q(description__icontains=g["q"]))
    return qs


def filter_context(request):
    return {
        "projects": Project.objects.for_user(request.user).exclude(status="archived"),
        "types": ProjectType.objects.for_user(request.user),
        "statuses": Task.Status.choices,
        "priorities": Task.PRIORITIES,
    }


class TaskList(OwnedQuerysetMixin, ListView):
    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related("project", "project__type")
        qs = qs.filter(parent__isnull=True)
        if "status" not in self.request.GET and self.request.GET.get("concluidas") != "1":
            qs = qs.exclude(status="done")
        return filter_tasks(self.request, qs)

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(filter_context(self.request))
        ctx["inbox_count"] = Task.objects.for_user(self.request.user).filter(
            project__isnull=True, parent__isnull=True).exclude(status="done").count()
        return ctx


def kanban(request):
    qs = filter_tasks(request, Task.objects.for_user(request.user).filter(parent__isnull=True)
                      .select_related("project", "project__type"))
    done_cutoff = timezone.now() - timedelta(days=14)
    columns = []
    for value, label in Task.Status.choices:
        items = qs.filter(status=value)
        if value == "done":
            items = items.filter(completed_at__gte=done_cutoff)
        columns.append({"value": value, "label": label, "tasks": items})
    return render(request, "tasks/kanban.html", {"columns": columns, **filter_context(request)})


class TaskCreate(OwnedFormMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_message = "Tarefa criada."

    def get_initial(self):
        g = self.request.GET
        init = {}
        if g.get("projeto", "").isdigit():
            init["project"] = Project.objects.filter(owner=self.request.user, pk=g["projeto"]).first()
        if g.get("pai", "").isdigit():
            init["parent"] = Task.objects.filter(owner=self.request.user, pk=g["pai"]).first()
        if g.get("prazo"):
            init["due_date"] = g["prazo"]
        return init

    def form_valid(self, form):
        resp = super().form_valid(form)
        t = self.object
        if t.project:
            log_activity(self.request.user, f"Tarefa “{t.title}” criada.", t.project)
        return resp

    def get_success_url(self):
        return self.request.GET.get("next") if self.request.GET.get("next", "").startswith("/") else self.object.get_absolute_url()


class TaskUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_message = "Tarefa atualizada."

    def get_success_url(self):
        return self.object.get_absolute_url()


class TaskDetail(OwnedQuerysetMixin, DetailView):
    model = Task
    template_name = "tasks/task_detail.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["subtasks"] = self.object.descendants()
        ctx["ancestors"] = self.object.ancestors()
        ctx["checklist_form"] = ChecklistForm()
        ctx["notes"] = self.object.notes.all()
        return ctx


class TaskDelete(OwnedQuerysetMixin, DeleteView):
    model = Task
    template_name = "components/confirm_delete.html"
    success_url = reverse_lazy("tasks:list")

    def form_valid(self, form):
        messages.success(self.request, "Tarefa excluída.")
        return super().form_valid(form)


def _record_status(request, task, new_status):
    spawned = task.set_status(new_status)
    if task.project and new_status == Task.Status.DONE:
        log_activity(request.user, f"Tarefa “{task.title}” concluída.", task.project)
    return spawned


@require_POST
def set_status(request, pk):
    """Muda o status (Kanban/lista via HTMX). Retorna o card/linha atualizado."""
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    status = request.POST.get("status")
    if status not in Task.Status.values:
        return HttpResponse(status=400)
    _record_status(request, task, status)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Refresh"] = "true"
        return resp
    return redirect(request.POST.get("next") or task.get_absolute_url())


@require_POST
def toggle_done(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    _record_status(request, task, Task.Status.TODO if task.status == Task.Status.DONE else Task.Status.DONE)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Refresh"] = "true"
        return resp
    return redirect(request.POST.get("next") or task.get_absolute_url())


# ---------- checklist (HTMX) ----------
def _checklist_partial(request, task):
    return render(request, "tasks/_checklist.html", {"task": task, "checklist_form": ChecklistForm()})


@require_POST
def checklist_add(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    form = ChecklistForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.task = task
        item.position = task.checklist.count()
        item.save()
    return _checklist_partial(request, task)


@require_POST
def checklist_toggle(request, pk):
    item = get_object_or_404(ChecklistItem, pk=pk, task__owner=request.user)
    item.done = not item.done
    item.save(update_fields=["done"])
    return _checklist_partial(request, item.task)


@require_POST
def checklist_delete(request, pk):
    item = get_object_or_404(ChecklistItem, pk=pk, task__owner=request.user)
    task = item.task
    item.delete()
    return _checklist_partial(request, task)
