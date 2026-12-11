from django.urls import path

from . import views

app_name = "core"
urlpatterns = [
    path("busca/", views.search, name="search"),
    path("design-system/", views.design_system, name="design_system"),
]
