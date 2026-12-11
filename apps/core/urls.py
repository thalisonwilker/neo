from django.urls import path

from . import views

app_name = "core"
urlpatterns = [
    path("busca/", views.search, name="search"),
    path("markdown/preview/", views.markdown_preview, name="markdown_preview"),
    path("design-system/", views.design_system, name="design_system"),
]
