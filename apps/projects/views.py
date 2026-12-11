from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity

from .forms import ProjectForm, ProjectTypeForm
from .models import Project, ProjectType


# ---------- Tipos de projeto ----------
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
    success_message = "Projeto criado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Projeto “{self.object.name}” criado.", self.object)
        return resp


class ProjectUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/project_form.html"
    success_message = "Projeto atualizado."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Projeto “{self.object.name}” atualizado.", self.object)
        return resp


class ProjectDetail(OwnedQuerysetMixin, DetailView):
    model = Project
    template_name = "projects/project_detail.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        p = self.object
        ctx["tasks"] = p.tasks.filter(parent__isnull=True).order_by("status", "due_date")
        ctx["notes"] = p.notes.all()[:10]
        ctx["events"] = p.events.all()[:10]
        ctx["activities"] = p.activities.all()[:20]
        return ctx


class ProjectDelete(OwnedQuerysetMixin, DeleteView):
    model = Project
    template_name = "components/confirm_delete.html"
    success_url = reverse_lazy("projects:list")

    def form_valid(self, form):
        messages.success(self.request, "Projeto excluído.")
        return super().form_valid(form)


class ProjectArchive(View):
    def post(self, request, pk):
        p = get_object_or_404(Project, pk=pk, owner=request.user)
        if p.status == Project.Status.ARCHIVED:
            p.status = Project.Status.ACTIVE
            log_activity(request.user, f"Projeto “{p.name}” restaurado.", p)
        else:
            p.status = Project.Status.ARCHIVED
            log_activity(request.user, f"Projeto “{p.name}” arquivado.", p)
        p.save(update_fields=["status", "updated_at"])
        return redirect(p.get_absolute_url())
