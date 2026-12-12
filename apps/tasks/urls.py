from django.urls import path

from . import views

app_name = "tasks"
urlpatterns = [
    path("", views.TaskList.as_view(), name="list"),
    path("kanban/", views.kanban, name="kanban"),
    path("nova/", views.TaskCreate.as_view(), name="create"),
    path("<int:pk>/", views.TaskDetail.as_view(), name="detail"),
    path("<int:pk>/editar/", views.TaskUpdate.as_view(), name="update"),
    path("<int:pk>/excluir/", views.TaskDelete.as_view(), name="delete"),
    path("<int:pk>/status/", views.set_status, name="set_status"),
    path("<int:pk>/projeto/", views.set_work_project, name="set_work_project"),
    path("<int:pk>/concluir/", views.toggle_done, name="toggle_done"),
    path("<int:pk>/subtarefas/concluir/", views.complete_subtasks, name="complete_subtasks"),
    path("<int:pk>/checklist/", views.checklist_add, name="checklist_add"),
    path("<int:pk>/dependencias/", views.dep_add, name="dep_add"),
    path("<int:pk>/dependencias/<int:did>/remover/", views.dep_remove, name="dep_remove"),
    path("<int:pk>/comentarios/", views.comment_add, name="comment_add"),
    path("checklist/<int:pk>/alternar/", views.checklist_toggle, name="checklist_toggle"),
    path("checklist/<int:pk>/excluir/", views.checklist_delete, name="checklist_delete"),
]
