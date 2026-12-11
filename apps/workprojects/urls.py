from django.urls import path

from . import views as v

app_name = "workprojects"
urlpatterns = [
    path("", v.project_list, name="list"),
    path("novo/", v.project_form, name="create"),
    path("<int:pk>/", v.project_detail, name="detail"),
    path("<int:pk>/editar/", v.project_form, name="update"),
    path("<int:pk>/arquivar/", v.project_archive, name="archive"),
    path("<int:pk>/excluir/", v.project_delete, name="delete"),
]
