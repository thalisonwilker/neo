from django.urls import path

from . import views

app_name = "calendar"
urlpatterns = [
    path("", views.index, name="index"),
    path("feed/", views.feed, name="feed"),
    path("evento/novo/", views.EventCreate.as_view(), name="create"),
    path("evento/<int:pk>/", views.EventUpdate.as_view(), name="update"),
    path("evento/<int:pk>/excluir/", views.EventDelete.as_view(), name="delete"),
]
