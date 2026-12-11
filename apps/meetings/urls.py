from django.urls import path

from . import views as v

app_name = "meetings"
urlpatterns = [
    path("", v.meeting_list, name="list"),
    path("nova/", v.meeting_form, name="create"),
    path("<int:pk>/", v.meeting_detail, name="detail"),
    path("<int:pk>/editar/", v.meeting_form, name="update"),
    path("<int:pk>/arquivar/", v.meeting_archive, name="archive"),
    path("<int:pk>/reagendar/", v.meeting_reschedule, name="reschedule"),
    path("<int:pk>/excluir/", v.meeting_delete, name="delete"),
]
