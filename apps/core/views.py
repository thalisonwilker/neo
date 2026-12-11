from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.notes.models import Note
from apps.projects.models import Project
from apps.tasks.models import Task


@require_GET
def search(request):
    q = request.GET.get("q", "").strip()
    ctx = {"q": q, "projects": [], "tasks": [], "notes": []}
    if q:
        u = request.user
        ctx["projects"] = Project.objects.for_user(u).filter(Q(name__icontains=q) | Q(description__icontains=q))[:20]
        ctx["tasks"] = Task.objects.for_user(u).filter(Q(title__icontains=q) | Q(description__icontains=q))[:20]
        ctx["notes"] = Note.objects.for_user(u).filter(Q(title__icontains=q) | Q(body__icontains=q))[:20]
    return render(request, "core/search.html", ctx)
