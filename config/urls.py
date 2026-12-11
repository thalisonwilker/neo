from django.contrib import admin
from django.http import HttpResponsePermanentRedirect
from django.urls import include, path, re_path


def legacy_projects_redirect(request, rest):
    """/projetos/… (antigo nome de Workspace) → /workspaces/…"""
    qs = request.META.get("QUERY_STRING")
    return HttpResponsePermanentRedirect(f"/workspaces/{rest}" + (f"?{qs}" if qs else ""))


urlpatterns = [
    path("admin/", admin.site.urls),
    path("contas/", include("apps.accounts.urls")),
    path("workspaces/", include("apps.projects.urls")),
    re_path(r"^projetos/(?P<rest>.*)$", legacy_projects_redirect),
    path("workspaces/<int:project_pk>/epicos/", include("apps.epics.urls")),
    path("workspaces/<int:project_pk>/financeiro/", include("apps.finance.urls")),
    path("financeiro/", include("apps.finance.urls_home")),
    path("workspaces/<int:workspace_pk>/projetos/", include("apps.workprojects.urls")),
    path("workspaces/<int:workspace_pk>/reunioes/", include("apps.meetings.urls")),
    path("reunioes/", include("apps.meetings.urls_global")),
    path("tarefas/", include("apps.tasks.urls")),
    path("calendario/", include("apps.calendar_app.urls")),
    path("notas/", include("apps.notes.urls")),
    path("metas/", include("apps.goals.urls")),
    path("metricas/", include("apps.analytics.urls")),
    path("", include("apps.core.urls")),
    path("", include("apps.dashboard.urls")),
]

handler403 = "apps.core.views.error_403"
handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"
