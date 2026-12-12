from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.workprojects.context import INACTIVE_STATUSES, current_project, with_project

from .forms import ProjectForm, ProjectTypeForm
from .models import Project, ProjectType


# ---------- Tipos de workspace ----------
class TypeList(OwnedQuerysetMixin, ListView):
    model = ProjectType
    template_name = "projects/type_list.html"
    context_object_name = "types"

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.GET.get("arquivados") != "1":
            qs = qs.filter(archived=False)
        return qs


class TypeCreate(OwnedFormMixin, CreateView):
    model = ProjectType
    form_class = ProjectTypeForm
    template_name = "projects/type_form.html"
    success_url = reverse_lazy("projects:type_list")
    success_message = "Tipo criado."


class TypeUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = ProjectType
    form_class = ProjectTypeForm
    template_name = "projects/type_form.html"
    success_url = reverse_lazy("projects:type_list")
    success_message = "Tipo atualizado."


class TypeArchive(View):
    def post(self, request, pk):
        t = get_object_or_404(ProjectType, pk=pk, owner=request.user)
        t.archived = not t.archived
        t.save(update_fields=["archived", "updated_at"])
        messages.success(request, "Tipo arquivado." if t.archived else "Tipo restaurado.")
        return redirect("projects:type_list")


# ---------- Projetos ----------
class ProjectList(OwnedQuerysetMixin, ListView):
    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    paginate_by = 24

    def get_queryset(self):
        qs = super().get_queryset().select_related("type").prefetch_related("tags")
        g = self.request.GET
        if g.get("status"):
            qs = qs.filter(status=g["status"])
        elif g.get("arquivados") != "1":
            qs = qs.exclude(status=Project.Status.ARCHIVED)
        if g.get("tipo", "").isdigit():
            qs = qs.filter(type_id=g["tipo"])
        if g.get("prioridade", "").isdigit():
            qs = qs.filter(priority=g["prioridade"])
        if g.get("q"):
            qs = qs.filter(Q(name__icontains=g["q"]) | Q(description__icontains=g["q"]))
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(types=ProjectType.objects.filter(owner=self.request.user), statuses=Project.Status.choices,
                   priorities=Project.Priority.choices)
        return ctx


class ProjectCreate(OwnedFormMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/project_form.html"
    success_message = "Workspace criado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Workspace “{self.object.name}” criado.", self.object)
        return resp


class ProjectUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/project_form.html"
    success_message = "Workspace atualizado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Workspace “{self.object.name}” atualizado.", self.object)
        return resp


from apps.dashboard import services as dashboard_services  # noqa: E402


class ProjectDetail(OwnedQuerysetMixin, DetailView):
    """Dashboard individual do projeto (workspace contextual)."""

    model = Project
    template_name = "projects/dashboard.html"

    def get_queryset(self):
        return super().get_queryset().select_related("type").prefetch_related("tags")

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        p = self.object
        today = timezone.localdate()
        tasks = p.tasks.exclude(status="canceled")  # subtarefas contam como tarefas
        selected = current_project(self.request, p)
        if selected:
            tasks = tasks.filter(work_project=selected)
        agg = tasks.aggregate(
            total=Count("id"), done=Count("id", filter=Q(status="done")),
            overdue=Count("id", filter=Q(due_date__lt=today) & ~Q(status__in=("done", "canceled"))),
            today=Count("id", filter=Q(due_date=today) & ~Q(status__in=("done", "canceled"))))
        base = reverse("dashboard:project_tasks", args=[p.pk])
        wp = p.work_projects
        wp_url = reverse("workprojects:list", args=[p.pk])
        fin = None
        if p.finance_enabled:
            from apps.finance import services as fin_svc
            start, end = fin_svc.period_bounds("tudo")
            ind = fin_svc.indicators(self.request.user, [p], start, end, p.finance_currency, work_project=selected)
            fin = {"currency": p.finance_currency, "balance": ind["balance"], "received": ind["received"], "paid": ind["paid"],
                   "url": reverse("finance:dashboard", args=[p.pk])}
        ctx.update(
            stats=agg, pct=round(agg["done"] * 100 / agg["total"]) if agg["total"] else (100 if p.status == "done" else 0),
            task_cards=[
                {"label": "Todas as tarefas", "value": agg["total"], "icon": "list-check", "tone": "blue", "url": with_project(base + "?concluidas=1", selected)},
                {"label": "Para hoje", "value": agg["today"], "icon": "calendar-event", "tone": "purple", "url": with_project(base + "?prazo=hoje", selected)},
                {"label": "Em atraso", "value": agg["overdue"], "icon": "clock-exclamation", "tone": "red", "url": with_project(base + "?prazo=atrasadas", selected)},
                {"label": "Concluídas", "value": agg["done"], "icon": "circle-check", "tone": "green", "url": with_project(base + "?status=done", selected)},
            ],
            project_cards=[
                {"label": "Ativos", "value": wp.filter(archived=False, status="active").count(), "icon": "player-play", "tone": "green", "url": wp_url + "?status=active"},
                {"label": "Inativos", "value": wp.filter(archived=False, status__in=INACTIVE_STATUSES).count(), "icon": "player-pause", "tone": "yellow", "url": wp_url + "?grupo=inativos"},
                {"label": "Encerrados", "value": wp.filter(archived=False, status__in=("done", "canceled")).count(), "icon": "circle-check", "tone": "blue", "url": wp_url + "?grupo=encerrados"},
                {"label": "Arquivados", "value": wp.filter(archived=True).count(), "icon": "archive", "tone": "purple", "url": wp_url + "?arquivados=1"},
            ],
            delivery_items=[("Commits", "git-commit"), ("Deploys", "rocket"), ("PRs abertos", "git-pull-request"), ("PRs mesclados", "git-merge"), ("PRs recusados", "git-pull-request-closed")],
            productivity=dashboard_services.productivity(self.request.user, 7, p, selected), fin=fin,
            goals=p.goals.filter(owner=self.request.user, status="active")[:3],
        )
        return ctx


class ProjectDelete(OwnedQuerysetMixin, DeleteView):
    model = Project
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("projects:list")

    def form_valid(self, form):
        messages.success(self.request, "Workspace excluído.")
        return super().form_valid(form)


class ProjectArchive(View):
    def post(self, request, pk):
        p = get_object_or_404(Project, pk=pk, owner=request.user)
        if p.status == Project.Status.ARCHIVED:
            p.status = Project.Status.ACTIVE
            log_activity(request.user, f"Workspace “{p.name}” restaurado.", p)
        else:
            p.status = Project.Status.ARCHIVED
            log_activity(request.user, f"Workspace “{p.name}” arquivado.", p)
        p.save(update_fields=["status", "updated_at"])
        return redirect(p.get_absolute_url())
