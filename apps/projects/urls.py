from django.urls import path

from . import views

app_name = "projects"
urlpatterns = [
    path("", views.ProjectList.as_view(), name="list"),
    path("novo/", views.ProjectCreate.as_view(), name="create"),
    path("<int:pk>/", views.ProjectDetail.as_view(), name="detail"),
    path("<int:pk>/editar/", views.ProjectUpdate.as_view(), name="update"),
    path("<int:pk>/excluir/", views.ProjectDelete.as_view(), name="delete"),
    path("<int:pk>/arquivar/", views.ProjectArchive.as_view(), name="archive"),
    path("tipos/", views.TypeList.as_view(), name="type_list"),
    path("tipos/novo/", views.TypeCreate.as_view(), name="type_create"),
    path("tipos/<int:pk>/editar/", views.TypeUpdate.as_view(), name="type_update"),
    path("tipos/<int:pk>/arquivar/", views.TypeArchive.as_view(), name="type_archive"),
]
