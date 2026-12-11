from django.urls import path

from . import views

app_name = "goals"
urlpatterns = [
    path("", views.GoalList.as_view(), name="list"),
    path("nova/", views.GoalCreate.as_view(), name="create"),
    path("<int:pk>/", views.GoalDetail.as_view(), name="detail"),
    path("<int:pk>/editar/", views.GoalUpdate.as_view(), name="update"),
    path("<int:pk>/excluir/", views.GoalDelete.as_view(), name="delete"),
]
