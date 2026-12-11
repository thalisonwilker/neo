from django.urls import path

from . import views as v

app_name = "meetings_global"
urlpatterns = [path("", v.global_list, name="list")]
