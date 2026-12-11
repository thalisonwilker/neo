from django.urls import path

from . import views, workspace

app_name = "dashboard"
urlpatterns = [
    path("", views.home, name="home"),
    path("painel/tarefa/<int:pk>/alternar/", views.toggle_task, name="toggle_task"),
    path("painel/semana/", views.week, name="week"),
    path("painel/produtividade/", views.productivity, name="productivity"),
    path("workspaces/<int:pk>/tarefas/", workspace.tasks, name="project_tasks"),
    path("workspaces/<int:pk>/kanban/", workspace.kanban, name="project_kanban"),
    path("workspaces/<int:pk>/calendario/", workspace.calendar, name="project_calendar"),
    path("workspaces/<int:pk>/anotacoes/", workspace.notes, name="project_notes"),
    path("workspaces/<int:pk>/metas/", workspace.goals, name="project_goals"),
    path("workspaces/<int:pk>/atividades/", workspace.activities, name="project_activities"),
]
