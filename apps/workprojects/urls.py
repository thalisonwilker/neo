from django.urls import path

from . import views as v

app_name = "workprojects"
urlpatterns = [
    path("", v.project_list, name="list"),
    path("novo/", v.project_form, name="create"),
    path("novo/rapido/", v.project_quick, name="quick"),
    path("<int:pk>/", v.project_detail, name="detail"),
    path("<int:pk>/editar/", v.project_form, name="update"),
    path("<int:pk>/objetivos/", v.project_objectives, name="objectives"),
    path("<int:pk>/favorito/", v.project_favorite, name="favorite"),
    path("<int:pk>/status/", v.project_status, name="set_status"),
    path("<int:pk>/arquivar/", v.project_archive, name="archive"),
    path("<int:pk>/excluir/", v.project_delete, name="delete"),
]
