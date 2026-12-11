from django.urls import path

from . import views as v

app_name = "epics"
urlpatterns = [
    path("", v.epic_list, name="list"),
    path("roadmap/", v.roadmap, name="roadmap"),
    path("novo/", v.epic_form, name="create"),
    path("widget/", v.project_widget, name="widget"),
    path("status/", v.statuses, name="statuses"),
    path("status/<int:sid>/", v.status_update, name="status_update"),
    path("status/<int:sid>/excluir/", v.status_delete, name="status_delete"),
    path("marcos/", v.milestones, name="milestones"),
    path("marcos/<int:mid>/editar/", v.milestones, name="milestone_edit"),
    path("marcos/<int:mid>/alternar/", v.milestone_toggle, name="milestone_toggle"),
    path("marcos/<int:mid>/excluir/", v.milestone_delete, name="milestone_delete"),
    path("converter/<int:task_pk>/", v.epic_convert, name="convert"),
    path("<int:pk>/", v.epic_detail, name="detail"),
    path("<int:pk>/editar/", v.epic_form, name="update"),
    path("<int:pk>/duplicar/", v.epic_duplicate, name="duplicate"),
    path("<int:pk>/arquivar/", v.epic_archive, name="archive"),
    path("<int:pk>/status/", v.epic_set_status, name="set_status"),
    path("<int:pk>/criterios/", v.criterion_add, name="criterion_add"),
    path("<int:pk>/criterios/<int:cid>/alternar/", v.criterion_toggle, name="criterion_toggle"),
    path("<int:pk>/criterios/<int:cid>/excluir/", v.criterion_delete, name="criterion_delete"),
    path("<int:pk>/tarefas/nova/", v.task_add, name="task_add"),
    path("<int:pk>/tarefas/<int:tid>/concluir/", v.task_toggle, name="task_toggle"),
    path("<int:pk>/tarefas/<int:tid>/mover/", v.task_move, name="task_move"),
    path("<int:pk>/tarefas/<int:tid>/ordem/", v.task_order, name="task_order"),
    path("<int:pk>/dependencias/", v.dep_add, name="dep_add"),
    path("<int:pk>/dependencias/<int:did>/remover/", v.dep_remove, name="dep_remove"),
]
