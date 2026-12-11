from django.db.models import Count, Q
from django.utils import timezone

GLOBAL_LAYOUT = "layouts/global_workspace.html"
PROJECT_LAYOUT = "layouts/project_workspace.html"


def _workspace_project_pk(request):
    rm = getattr(request, "resolver_match", None)
    if not rm or "pk" not in rm.kwargs:
        return None
    ok = (rm.namespace == "projects" and rm.url_name in {"detail", "update"}) or \
         (rm.namespace == "dashboard" and rm.url_name.startswith("project_"))
    return rm.kwargs["pk"] if ok else None


def workspace(request):
    """Escolhe o layout (global ou do projeto) e fornece os dados de navegação."""
    ctx = {"layout_template": GLOBAL_LAYOUT}
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated or request.headers.get("HX-Request"):
        return ctx
    from apps.projects.models import DEFAULT_TYPES, Project, ProjectType
    from apps.projects.modules import modules_for
    from apps.tasks.models import Task

    pk = _workspace_project_pk(request)
    project = Project.objects.select_related("type").filter(pk=pk, owner=user).first() if pk else None
    if project:
        ctx.update(
            layout_template=PROJECT_LAYOUT, ws_project=project,
            ws_modules=[{"key": m.key, "label": m.label, "icon": m.icon, "url": m.url(project)}
                        for m in modules_for(project)],
            ws_projects=list(Project.objects.for_user(user).filter(status__in=["active", "planned", "paused"])
                             .select_related("type").order_by("name")[:30]),
        )
    else:
        # Só áreas em uso: com projetos, ou criadas pelo usuário (os tipos padrão sem projetos ficam ocultos).
        defaults = [name for name, _, _ in DEFAULT_TYPES]
        ctx["nav_areas"] = list(
            ProjectType.objects.for_user(user).filter(archived=False)
            .annotate(active_count=Count("projects", filter=Q(projects__status="active")),
                      total_count=Count("projects"))
            .filter(Q(total_count__gt=0) | ~Q(name__in=defaults)))
    open_tasks = Task.objects.for_user(user).exclude(status="done")
    ctx["nav_inbox_count"] = open_tasks.filter(project__isnull=True, parent__isnull=True).count()
    overdue = open_tasks.filter(due_date__lt=timezone.localdate())
    ctx["nav_overdue_count"] = overdue.count()
    ctx["nav_overdue"] = list(overdue.order_by("due_date")[:5])
    return ctx
