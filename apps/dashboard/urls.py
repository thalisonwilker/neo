from django.urls import path

from . import views, workspace

app_name = "dashboard"
urlpatterns = [
    path("", views.home, name="home"),
    path("painel/tarefa/<int:pk>/alternar/", views.toggle_task, name="toggle_task"),
    path("painel/semana/", views.week, name="week"),
    path("painel/produtividade/", views.productivity, name="productivity"),
    path("projetos/<int:pk>/tarefas/", workspace.tasks, name="project_tasks"),
    path("projetos/<int:pk>/kanban/", workspace.kanban, name="project_kanban"),
    path("projetos/<int:pk>/calendario/", workspace.calendar, name="project_calendar"),
    path("projetos/<int:pk>/anotacoes/", workspace.notes, name="project_notes"),
    path("projetos/<int:pk>/metas/", workspace.goals, name="project_goals"),
    path("projetos/<int:pk>/atividades/", workspace.activities, name="project_activities"),
]
