from django.urls import path

from . import views

app_name = "notes"
urlpatterns = [
    path("", views.NoteList.as_view(), name="list"),
    path("nova/", views.NoteCreate.as_view(), name="create"),
    path("rapida/", views.QuickNote.as_view(), name="quick"),
    path("<int:pk>/", views.NoteDetail.as_view(), name="detail"),
    path("<int:pk>/editar/", views.NoteUpdate.as_view(), name="update"),
    path("<int:pk>/excluir/", views.NoteDelete.as_view(), name="delete"),
    path("<int:pk>/favorita/", views.NoteFavorite.as_view(), name="favorite"),
]
