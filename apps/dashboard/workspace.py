"""Páginas do workspace de um projeto.

Reutilizam as views existentes (tarefas, Kanban, anotações, metas, calendário) com o filtro de projeto
fixado — o isolamento por usuário continua sendo aplicado por elas e o projeto é validado aqui.
"""
from functools import wraps

from django.shortcuts import get_object_or_404, render

from apps.calendar_app import views as calendar_views
from apps.core.models import Activity
from apps.goals.views import GoalList
from apps.notes.views import NoteList
from apps.projects.models import Project
from apps.tasks import views as task_views
from apps.workprojects.context import ALL, current_project


def scoped(view):
    """Decora uma view já existente para operar dentro de um projeto do usuário."""
    @wraps(view)
    def wrapper(request, pk):
        project = get_object_or_404(Project, pk=pk, owner=request.user)
        q = request.GET.copy()
        q["projeto"] = str(project.pk)
        selected = current_project(request, project)
        if selected:
            q["wp"] = str(selected.pk)
        elif q.get("wp") != ALL:
            q.pop("wp", None)
        request.GET = q
        return view(request)
    return wrapper


tasks = scoped(task_views.TaskList.as_view())
kanban = scoped(task_views.kanban)
notes = scoped(NoteList.as_view())
goals = scoped(GoalList.as_view())
calendar = scoped(calendar_views.index)


def activities(request, pk):
    project = get_object_or_404(Project, pk=pk, owner=request.user)
    items = Activity.objects.for_user(request.user).filter(project=project)[:100]
    return render(request, "projects/activities.html", {"activities": items, "project": project})
