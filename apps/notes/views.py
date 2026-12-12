from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity
from apps.projects.models import Project
from apps.workprojects.context import current_project

from .forms import NoteForm
from .models import Note


class NoteList(OwnedQuerysetMixin, ListView):
    model = Note
    template_name = "notes/note_list.html"
    context_object_name = "notes"
    paginate_by = 24

    def get_queryset(self):
        qs = super().get_queryset().select_related("project").prefetch_related("tags")
        g = self.request.GET
        if g.get("q"):
            qs = qs.filter(Q(title__icontains=g["q"]) | Q(body__icontains=g["q"]) | Q(tags__name__icontains=g["q"])).distinct()
        if g.get("favoritas") == "1":
            qs = qs.filter(favorite=True)
        if g.get("tag"):
            qs = qs.filter(tags__name=g["tag"])
        if g.get("projeto", "").isdigit():
            qs = qs.filter(project_id=g["projeto"])
            if g.get("wp", "").isdigit():
                qs = qs.filter(work_project_id=g["wp"])
        return qs


class NoteCreate(OwnedFormMixin, CreateView):
    model = Note
    form_class = NoteForm
    template_name = "notes/note_form.html"
    success_message = "Anotação criada."

    def form_valid(self, form):
        resp = super().form_valid(form)
        log_activity(self.request.user, f"Anotação “{self.object.title}” criada.", self.object.project)
        return resp

    def get_initial(self):
        g, init = self.request.GET, {}
        if g.get("projeto", "").isdigit():
            init["project"] = g["projeto"]
            workspace = Project.objects.filter(pk=g["projeto"], owner=self.request.user).first()
            if workspace:
                init["work_project"] = g.get("work_project") or current_project(self.request, workspace)
        if g.get("tarefa", "").isdigit():
            init["task"] = g["tarefa"]
        if g.get("epico", "").isdigit():
            init["epic"] = g["epico"]
        return init


class NoteUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Note
    form_class = NoteForm
    template_name = "notes/note_form.html"
    success_message = "Anotação atualizada."


class NoteDetail(OwnedQuerysetMixin, DetailView):
    model = Note
    template_name = "notes/note_detail.html"


class NoteDelete(OwnedQuerysetMixin, DeleteView):
    model = Note
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("notes:list")

    def form_valid(self, form):
        messages.success(self.request, "Anotação excluída.")
        return super().form_valid(form)


class NoteFavorite(View):
    def post(self, request, pk):
        n = get_object_or_404(Note, pk=pk, owner=request.user)
        n.favorite = not n.favorite
        n.save(update_fields=["favorite"])
        return redirect(request.POST.get("next") or n.get_absolute_url())


class QuickNote(View):
    """Anotação rápida da Home."""

    def post(self, request):
        text = request.POST.get("body", "").strip()
        if text:
            note = Note.objects.create(owner=request.user, title=(text.splitlines()[0][:60] or "Anotação rápida"), body=text)
            log_activity(request.user, f"Anotação “{note.title}” criada.")
            messages.success(request, "Anotação salva.")
        return redirect("dashboard:home")
