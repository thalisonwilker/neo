from django.urls import path

from . import views as v

app_name = "finance_home"
urlpatterns = [path("ocultar-valores/", v.toggle_hide, name="toggle_hide")]
