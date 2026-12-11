from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin

from .forms import GoalForm
from .models import Goal


class GoalList(OwnedQuerysetMixin, ListView):
    model = Goal
    template_name = "goals/goal_list.html"
    context_object_name = "goals"

    def get_queryset(self):
        qs = super().get_queryset().prefetch_related("projects", "tasks")
        s = self.request.GET.get("status")
        return qs.filter(status=s) if s in Goal.Status.values else qs


class GoalCreate(OwnedFormMixin, CreateView):
    model = Goal
    form_class = GoalForm
    template_name = "goals/goal_form.html"
    success_url = reverse_lazy("goals:list")
    success_message = "Meta criada."


class GoalUpdate(OwnedQuerysetMixin, OwnedFormMixin, UpdateView):
    model = Goal
    form_class = GoalForm
    template_name = "goals/goal_form.html"
    success_message = "Meta atualizada."

    def get_success_url(self):
        return self.object.get_absolute_url()


class GoalDetail(OwnedQuerysetMixin, DetailView):
    model = Goal
    template_name = "goals/goal_detail.html"


class GoalDelete(OwnedQuerysetMixin, DeleteView):
    model = Goal
    template_name = "components/confirm_delete.html"
    success_url = reverse_lazy("goals:list")

    def form_valid(self, form):
        messages.success(self.request, "Meta excluída.")
        return super().form_valid(form)
