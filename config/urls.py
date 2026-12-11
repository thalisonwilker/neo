from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("contas/", include("apps.accounts.urls")),
    path("projetos/", include("apps.projects.urls")),
    path("projetos/<int:project_pk>/epicos/", include("apps.epics.urls")),
    path("projetos/<int:project_pk>/financeiro/", include("apps.finance.urls")),
    path("financeiro/", include("apps.finance.urls_home")),
    path("tarefas/", include("apps.tasks.urls")),
    path("calendario/", include("apps.calendar_app.urls")),
    path("notas/", include("apps.notes.urls")),
    path("metas/", include("apps.goals.urls")),
    path("metricas/", include("apps.analytics.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.dashboard.urls")),
]
