from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.workspace import get_workspace

from .forms import MeetingForm
from .models import Meeting


def _crumbs(ws, *tail):
    return [("Workspaces", reverse("projects:list")), (ws.name, ws.get_absolute_url()),
            ("Reuniões", reverse("meetings:list", args=[ws.pk])), *tail]


def _obj(request, ws, pk):
    return get_object_or_404(Meeting, pk=pk, workspace=ws, owner=request.user)


def meeting_list(request, workspace_pk):
    ws = get_workspace(request, workspace_pk)
    qs = Meeting.objects.for_user(request.user).filter(workspace=ws).select_related("work_project")
    now = timezone.now()
    upcoming = qs.filter(starts_at__gte=now).exclude(status="canceled").order_by("starts_at")
    past = qs.filter(starts_at__lt=now)[:30]
    return render(request, "meetings/list.html", {"ws": ws, "upcoming": upcoming, "past": past,
                                                  "breadcrumbs": _crumbs(ws)[:2] + [("Reuniões", None)]})


def meeting_detail(request, workspace_pk, pk):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk)
    return render(request, "meetings/detail.html", {"ws": ws, "obj": obj, "breadcrumbs": _crumbs(ws, (obj.title, None))})


def meeting_form(request, workspace_pk, pk=None):
    ws = get_workspace(request, workspace_pk)
    obj = _obj(request, ws, pk) if pk else None
    form = MeetingForm(request.POST or None, instance=obj, user=request.user, workspace=ws)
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
    qs = Meeting.objects.for_user(request.user).select_related("workspace")
    now = timezone.now()
    return render(request, "meetings/global_list.html", {
        "upcoming": qs.filter(starts_at__gte=now).exclude(status="canceled").order_by("starts_at"),
        "past": qs.filter(starts_at__lt=now)[:30]})
