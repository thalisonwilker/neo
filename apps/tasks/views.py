from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Prefetch, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.projects.models import Project, ProjectType
from apps.workprojects.context import current_project

from . import services
from .forms import ChecklistForm, TaskForm
from .models import ChecklistItem, Task, TaskComment, TaskDependency


BOARD_COLUMNS = [
    {"key": "todo", "label": "A fazer", "icon": "circle-dashed", "drop": "todo"},
    {"key": "doing", "label": "Fazendo", "icon": "player-play", "drop": "doing"},
    {"key": "late", "label": "Em atraso", "icon": "clock-exclamation", "drop": None},  # derivada do prazo
    {"key": "done", "label": "Finalizadas", "icon": "circle-check", "drop": "done"},
]
DONE_WINDOW_DAYS = 14
KANBAN_COLUMN_LIMIT = 50


def filter_tasks(request, qs):
    g = request.GET
    today = timezone.localdate()
    if g.get("projeto") == "inbox":
        qs = qs.filter(project__isnull=True, parent__isnull=True)
    elif g.get("projeto", "").isdigit():
        qs = qs.filter(project_id=g["projeto"])
    if g.get("wp", "").isdigit():
        qs = qs.filter(work_project_id=g["wp"])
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
        qs = qs.filter(due_date__lt=today).exclude(status__in=("done", "canceled"))
    elif prazo == "semana":
        qs = qs.filter(due_date__range=(today, today + timedelta(days=7)))
    elif prazo == "sem":
        qs = qs.filter(due_date__isnull=True)
    if g.get("q"):
        qs = qs.filter(Q(title__icontains=g["q"]) | Q(description__icontains=g["q"]))
    return qs


def filter_context(request):
    from apps.workprojects.models import WorkProject
    wps = WorkProject.objects.filter(owner=request.user, archived=False).select_related("workspace")
    if request.GET.get("projeto", "").isdigit():
        wps = wps.filter(workspace_id=request.GET["projeto"])
    return {
        "projects": Project.objects.for_user(request.user).exclude(status="archived"),
        "types": ProjectType.objects.for_user(request.user),
        "work_projects": wps,
        "statuses": Task.Status.choices,
        "priorities": Task.PRIORITIES,
    }


class TaskList(OwnedQuerysetMixin, ListView):
    """Tarefas em lista (tabela) ou quadro Kanban, com os mesmos filtros."""
    model = Task
    template_name = "tasks/task_list.html"
    context_object_name = "tasks"
    paginate_by = 50
    default_view = "lista"

    @property
    def view_mode(self):
        v = self.request.GET.get("vista") or self.default_view
        return v if v in ("lista", "kanban") else "lista"

    def get_paginate_by(self, queryset):
        return None if self.view_mode == "kanban" else self.paginate_by

    def get_queryset(self):
        qs = super().get_queryset().select_related("project", "project__type", "work_project")
        qs = qs.filter(parent__isnull=True).order_by(*Task._meta.ordering).prefetch_related(
            Prefetch("subtasks", queryset=Task.objects.order_by("status", "due_date", "id")))
        g = self.request.GET
        if self.view_mode == "kanban":
            if not g.get("status"):
                cutoff = timezone.now() - timedelta(days=DONE_WINDOW_DAYS)
                qs = qs.exclude(status="canceled").exclude(Q(status="done") & Q(completed_at__lt=cutoff))
        elif not g.get("status") and g.get("concluidas") != "1":
            qs = qs.exclude(status__in=("done", "canceled"))
        elif g.get("status") == "all":
            pass
        return filter_tasks(self.request, qs)

    def _urls(self):
        """Links Lista/Kanban preservando os filtros (no workspace usam as rotas do workspace)."""
        rm = self.request.resolver_match
        params = self.request.GET.copy()
        for k in ("page", "vista"):
            params.pop(k, None)
        if rm and rm.url_name in ("project_tasks", "project_kanban"):
            pk = rm.kwargs["pk"]
            params.pop("projeto", None)
            base_list, base_board = reverse("dashboard:project_tasks", args=[pk]), reverse("dashboard:project_kanban", args=[pk])
        else:
            base_list, base_board = reverse("tasks:list"), reverse("tasks:kanban")
        qs = params.urlencode()
        sep = "?" if qs else ""
        clear = base_board if self.view_mode == "kanban" else base_list
        context_only = {"wp"} if rm and rm.url_name in ("project_tasks", "project_kanban") else set()
        if context_only and params.get("wp"):  # "Limpar" mantém o projeto do cabeçalho
            clear += "?" + urlencode({"wp": params["wp"]})
        return {"list": base_list + sep + qs, "board": base_board + sep + qs, "clear": clear,
                "query": qs, "filtered": any(v for k, v in params.items() if k not in context_only)}

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(filter_context(self.request))
        ctx["inbox_count"] = Task.objects.for_user(self.request.user).filter(
            project__isnull=True, parent__isnull=True).exclude(status__in=("done", "canceled")).count()
        ctx["view_mode"] = self.view_mode
        ctx["urls"] = self._urls()
        for t in ctx["object_list"]:  # contagem a partir do prefetch, sem GROUP BY na consulta
            subs = t.subtasks.all()
            t.sub_total = len(subs)
            t.sub_done = sum(s.status == "done" for s in subs)
        if self.view_mode == "kanban":
            cols = [{**c, "tasks": []} for c in BOARD_COLUMNS]
            by_key = {c["key"]: c for c in cols}
            for t in ctx["object_list"]:
                key = t.board_column
                if key:
                    by_key[key]["tasks"].append(t)
            for c in cols:
                c["hidden"] = max(len(c["tasks"]) - KANBAN_COLUMN_LIMIT, 0)
                c["tasks"] = c["tasks"][:KANBAN_COLUMN_LIMIT]
            ctx["columns"] = cols
        return ctx


def kanban(request):
    """Mesma tela de tarefas, aberta no quadro."""
    return TaskList.as_view(default_view="kanban")(request)


def _task_crumbs(ws, last):
    if not ws:
        return []
    return [("Workspaces", reverse_lazy("projects:list")), (ws.name, ws.get_absolute_url()),
            ("Tarefas", reverse_lazy("dashboard:project_tasks", args=[ws.pk])), (last, None)]


class TaskCreate(OwnedFormMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = "tasks/task_form.html"
    success_message = "Tarefa criada."

    def get_workspace(self):
        g = self.request.GET
        if g.get("projeto", "").isdigit():
            return get_object_or_404(Project, owner=self.request.user, pk=g["projeto"])
        if g.get("pai", "").isdigit():
            parent = Task.objects.filter(owner=self.request.user, pk=g["pai"]).select_related("project").first()
            return parent.project if parent else None
        return None

    def get_form_kwargs(self):
        kw = super().get_form_kwargs()
        kw["workspace"] = self.get_workspace()
        return kw

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["workspace"] = self.get_workspace()
        ctx["form_heading"] = "Nova tarefa"
        ctx["breadcrumbs"] = _task_crumbs(ctx["workspace"], "Nova tarefa")
        return ctx

    def get_initial(self):
        g = self.request.GET
        init = {}
        if g.get("projeto", "").isdigit():
            init["project"] = Project.objects.filter(owner=self.request.user, pk=g["projeto"]).first()
        if g.get("work_project", "").isdigit():
            init["work_project"] = g["work_project"]
        if g.get("pai", "").isdigit():
            init["parent"] = Task.objects.filter(owner=self.request.user, pk=g["pai"]).first()
        if "work_project" not in init:  # subtarefa segue a tarefa pai; senão, o projeto em contexto
            parent, ws = init.get("parent"), self.get_workspace()
            if parent:
                init["work_project"] = parent.work_project_id
            elif ws:
                init["work_project"] = current_project(self.request, ws)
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

    def get_form_kwargs(self):
        kw = super().get_form_kwargs()
        kw["workspace"] = self.object.project
        return kw

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["workspace"] = self.object.project
        ctx["form_heading"] = "Editar tarefa"
        ctx["breadcrumbs"] = _task_crumbs(ctx["workspace"], self.object.title)
        return ctx

    def form_valid(self, form):
        previous = form.initial.get("status")
        resp = super().form_valid(form)
        _ask_subtasks(self.request, self.object, previous)
        return resp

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
        t = self.object
        ws = t.project
        tasks_url = reverse("dashboard:project_tasks", args=[ws.pk]) if ws else reverse("tasks:list")
        ctx["breadcrumbs"] = ([("Workspaces", reverse("projects:list")), (ws.name, ws.get_absolute_url())] if ws else []) \
            + [("Tarefas", tasks_url)] + [(a.title, a.get_absolute_url()) for a in ctx["ancestors"]] + [(t.title, None)]
        ctx["pending_deps"] = services.pending_dependencies(t)
        ctx["depends"] = list(t.dependencies.filter(kind="depends").select_related("other"))
        ctx["blocks"] = list(t.dependents.filter(kind="depends").select_related("task"))
        ctx["related"] = list(t.dependencies.filter(kind="related").select_related("other")) + \
            list(t.dependents.filter(kind="related").select_related("task"))
        ctx["dep_candidates"] = (Task.objects.filter(owner=t.owner, project_id=t.project_id).exclude(pk=t.pk)
                                 .exclude(status="canceled") if t.project_id else Task.objects.none())
        ctx["relations"] = services.RELATIONS
        ctx["comments"] = t.comments.all()
        ctx["statuses"] = Task.Status.choices
        ctx["available_projects"] = services.available_work_projects(t)
        subs = [s for s, _ in ctx["subtasks"]]
        ctx["sub_total"] = len([s for s in subs if s.status != "canceled"])
        ctx["sub_done"] = len([s for s in subs if s.status == "done"])
        ctx["sub_pct"] = round(ctx["sub_done"] * 100 / ctx["sub_total"]) if ctx["sub_total"] else 0
        items = list(t.checklist.all())
        ctx["check_done"] = sum(i.done for i in items)
        ctx["check_total"] = len(items)
        return ctx


class TaskDelete(OwnedQuerysetMixin, DeleteView):
    model = Task
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("tasks:list")

    def form_valid(self, form):
        messages.success(self.request, "Tarefa excluída.")
        return super().form_valid(form)


def _dependency_guard(request, task, new_status):
    """Impede concluir (sem confirmação) tarefa com dependências pendentes. Retorna True se bloqueou."""
    if new_status != Task.Status.DONE or request.POST.get("force"):
        return False
    pending = services.pending_dependencies(task)
    if pending:
        names = ", ".join(f"“{p.title}”" for p in pending[:3])
        messages.warning(request, f"“{task.title}” depende de tarefa(s) pendente(s): {names}. "
                                  "Conclua-as antes ou confirme na página da tarefa (Concluir mesmo assim).")
        return True
    return False


ASK_SUBTASKS = "ask_subtasks"  # id da tarefa recém-concluída com subtarefas abertas


def _ask_subtasks(request, task, previous_status):
    """Concluir a tarefa não conclui as subtarefas: a próxima página pergunta se é para concluí-las."""
    if task.status == Task.Status.DONE and previous_status != Task.Status.DONE and services.open_subtasks(task):
        request.session[ASK_SUBTASKS] = task.pk
        return True
    return False


def _record_status(request, task, new_status):
    previous = task.status
    spawned = task.set_status(new_status)
    _ask_subtasks(request, task, previous)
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
    blocked = _dependency_guard(request, task, status)
    if not blocked:
        _record_status(request, task, status)
    if "application/json" in request.headers.get("Accept", ""):  # quadro Kanban: move o card sem recarregar
        task.refresh_from_db()
        list(messages.get_messages(request))  # a mensagem do guard é devolvida no JSON, não na próxima página
        return JsonResponse({"ok": not blocked, "column": task.board_column, "status": task.status,
                             "status_label": task.get_status_display(), "late": task.board_column == "late",
                             "reload": request.session.get(ASK_SUBTASKS) == task.pk,
                             "message": "Conclua as dependências pendentes antes de finalizar esta tarefa." if blocked else ""})
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Refresh"] = "true"
        return resp
    return redirect(request.POST.get("next") or task.get_absolute_url())


@require_POST
def set_work_project(request, pk):
    """Adiciona, troca ou remove o projeto da tarefa (select do detalhe)."""
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    value = request.POST.get("work_project", "")
    work_project = None
    if value:
        if not value.isdigit():
            return HttpResponse(status=400)
        work_project = get_object_or_404(services.available_work_projects(task), pk=value)
    if (work_project.pk if work_project else None) == task.work_project_id:
        return redirect(task.get_absolute_url())
    try:
        moved = services.set_work_project(task, work_project)
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
        return redirect(task.get_absolute_url())
    if work_project:
        messages.success(request, f"Tarefa adicionada ao projeto “{work_project.name}”"
                         + (f" (workspace {task.project.name})." if moved else "."))
        log_activity(request.user, f"Tarefa “{task.title}” adicionada ao projeto “{work_project.name}”.", task.project)
    else:
        messages.success(request, "Tarefa removida do projeto.")
    return redirect(task.get_absolute_url())


@require_POST
def toggle_done(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    new = Task.Status.TODO if task.status == Task.Status.DONE else Task.Status.DONE
    if not _dependency_guard(request, task, new):
        _record_status(request, task, new)
    if request.headers.get("HX-Request"):
        resp = HttpResponse(status=204)
        resp["HX-Refresh"] = "true"
        return resp
    return redirect(request.POST.get("next") or task.get_absolute_url())


@require_POST
def complete_subtasks(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    done, blocked = services.complete_subtasks(task)
    if done:
        messages.success(request, f"{len(done)} subtarefa(s) concluída(s).")
        if task.project:
            log_activity(request.user, f"{len(done)} subtarefa(s) de “{task.title}” concluída(s).", task.project)
    if blocked:
        names = ", ".join(f"“{t.title}”" for t in blocked[:3])
        messages.warning(request, f"Continuam abertas por dependência pendente: {names}.")
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = task.get_absolute_url()
    return redirect(target)


# ---------- checklist (HTMX) ----------
def _checklist_partial(request, task):
    items = list(task.checklist.all())
    return render(request, "tasks/_checklist.html", {"task": task, "checklist_form": ChecklistForm(),
                  "check_done": sum(i.done for i in items), "check_total": len(items)})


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


@require_POST
def dep_add(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    other = Task.objects.filter(pk=request.POST.get("other", 0), owner=request.user).first()
    try:
        if other is None:
            raise ValidationError("Tarefa inválida.")
        services.link(task, other, request.POST.get("relation", ""))
    except ValidationError as e:
        messages.error(request, " ".join(e.messages))
    return redirect(task.get_absolute_url())


@require_POST
def dep_remove(request, pk, did):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    TaskDependency.objects.filter(Q(task=task) | Q(other=task), pk=did).delete()
    return redirect(task.get_absolute_url())


@require_POST
def comment_add(request, pk):
    task = get_object_or_404(Task, pk=pk, owner=request.user)
    body = request.POST.get("body", "").strip()
    if body:
        TaskComment.objects.create(owner=request.user, task=task, body=body)
    return redirect(task.get_absolute_url())
