from django.urls import path

from . import views

app_name = "core"
urlpatterns = [path("busca/", views.search, name="search")]
