from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from apps.core.mixins import OwnedFormMixin, OwnedQuerysetMixin
from apps.core.models import log_activity

from .forms import GoalForm
from .models import Goal


class GoalList(OwnedQuerysetMixin, ListView):
    model = Goal
    template_name = "goals/goal_list.html"
    context_object_name = "goals"

    def get_queryset(self):
        qs = super().get_queryset().prefetch_related("projects", "tasks")
        g = self.request.GET
        if g.get("projeto", "").isdigit():
            qs = qs.filter(projects=g["projeto"])
        return qs.filter(status=g["status"]) if g.get("status") in Goal.Status.values else qs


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

    def form_valid(self, form):
        reached = form.instance.pk and "status" in form.changed_data and form.cleaned_data["status"] == Goal.Status.DONE
        resp = super().form_valid(form)
        if reached:
            log_activity(self.request.user, f"Meta “{self.object.title}” atingida.")
        return resp

    def get_success_url(self):
        return self.object.get_absolute_url()


class GoalDetail(OwnedQuerysetMixin, DetailView):
    model = Goal
    template_name = "goals/goal_detail.html"


class GoalDelete(OwnedQuerysetMixin, DeleteView):
    model = Goal
    template_name = "components/feedback/confirm_delete.html"
    success_url = reverse_lazy("goals:list")

    def form_valid(self, form):
        messages.success(self.request, "Meta excluída.")
        return super().form_valid(form)
