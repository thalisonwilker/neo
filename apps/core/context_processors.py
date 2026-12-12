from django.db.models import Count, Q
from django.utils import timezone

from apps.projects.modules import normalize
from apps.workprojects import context as project_context

GLOBAL_LAYOUT = "layouts/global_workspace.html"
PROJECT_LAYOUT = "layouts/project_workspace.html"


def _workspace_project_pk(request):
    rm = getattr(request, "resolver_match", None)
    if not rm:
        return None
    if rm.namespace in ("workprojects", "meetings") and "workspace_pk" in rm.kwargs:
        return rm.kwargs["workspace_pk"]
    if rm.namespace in ("epics", "finance") and "project_pk" in rm.kwargs:
        return rm.kwargs["project_pk"]
    if rm.namespace == "tasks" and rm.url_name == "create":
        g = request.GET
        if g.get("projeto", "").isdigit():
            return int(g["projeto"])
        if g.get("pai", "").isdigit():
            from apps.tasks.models import Task
            return Task.objects.filter(pk=g["pai"], owner=request.user).values_list("project_id", flat=True).first()
        return None
    if rm.namespace == "tasks" and rm.url_name in ("update", "detail", "delete") and "pk" in rm.kwargs:
        from apps.tasks.models import Task
        return Task.objects.filter(pk=rm.kwargs["pk"], owner=request.user).values_list("project_id", flat=True).first()
    if "pk" not in rm.kwargs:
        return None
    ok = (rm.namespace == "projects" and rm.url_name in {"detail", "update"}) or \
         (rm.namespace == "dashboard" and rm.url_name.startswith("project_"))
    return rm.kwargs["pk"] if ok else None


def _module_item(m, project, path):
    url = m.url(project)
    active = path == url or (m.key == "epics" and path.startswith(url) and "/roadmap/" not in path) \
        or (m.key == "finance" and path.startswith(url.rsplit("financeiro", 1)[0] + "financeiro/"))
    return {"key": m.key, "label": m.label_for(project), "icon": m.icon, "url": url, "active": active}


def _grouped_menu(project, path, open_count):
    """Menu agrupado (Home/Entrega/Financeiro/IA/Integrações) do projeto do tipo Trabalho.
    Itens sem página existente ficam desabilitados ("em breve")."""
    from django.urls import reverse

    def item(label, icon, url=None, count=None, match=None):
        active = bool(url) and (path == url or bool(match and path.startswith(match)))
        return {"label": label, "icon": icon, "url": url, "active": active, "count": count}

    pk = project.pk
    epics = project.epics_enabled
    fin = project.finance_enabled
    base_fin = reverse("finance:dashboard", args=[pk]) if fin else None
    return [
        {"key": "home", "label": "Home", "icon": "home", "items": [
            item("Dashboard", "layout-dashboard", reverse("projects:detail", args=[pk])),
            item("Calendário", "calendar", reverse("dashboard:project_calendar", args=[pk])),
            item("Tarefas", "list-check", reverse("dashboard:project_tasks", args=[pk]), open_count),
            item("Reuniões", "users", reverse("meetings:list", args=[pk]), match=f"/workspaces/{pk}/reunioes/")]},
        {"key": "entrega", "label": "Entrega", "icon": "rocket", "items": [
            item("Projetos", "folders", reverse("workprojects:list", args=[pk]), match=f"/workspaces/{pk}/projetos/"),
            item("Roadmap", "route", reverse("epics:roadmap", args=[pk]) if epics else None),
            item("Objetivo", "target", reverse("dashboard:project_goals", args=[pk])),
            item("Épicos", "stack-2", reverse("epics:list", args=[pk]) if epics else None,
                 match=reverse("epics:list", args=[pk]) if epics else None)]},
        {"key": "financeiro", "label": "Financeiro", "icon": "coin", "items": [
            item("Dashboard", "chart-pie", base_fin),
            item("Receitas", "arrow-down-circle", reverse("finance:incomes", args=[pk]) if fin else None),
            item("Despesas", "arrow-up-circle", reverse("finance:expenses", args=[pk]) if fin else None)]},
        {"key": "ia", "label": "IA", "icon": "robot", "items": [
            item("Agentes", "robot"), item("Skills", "sparkles"), item("Workflows", "git-merge"), item("Automações", "bolt")]},
        {"key": "integracoes", "label": "Integrações", "icon": "plug-connected", "items": [item("Integrações", "plug-connected")]},
    ]


def _side_project(request, workspace, selected):
    """Projeto cuja sidebar é exibida: o da própria página (mesmo arquivado) ou o selecionado."""
    from apps.workprojects.models import WorkProject

    match = request.resolver_match
    if match.namespace == "workprojects" and "pk" in match.kwargs:
        return WorkProject.objects.for_user(request.user).filter(pk=match.kwargs["pk"], workspace=workspace).first()
    return selected


def _project_menu(request, workspace, project):
    """Menu do projeto (spec 007). Só entram módulos com página existente."""
    from django.urls import reverse

    match = request.resolver_match
    here = (match.namespace, match.url_name)
    wpk, pk = workspace.pk, project.pk

    def own(name):
        return reverse(f"workprojects:{name}", args=[wpk, pk])

    def scoped(name):
        return project_context.with_project(reverse(name, args=[wpk]), project)

    def item(label, icon, url, *routes, prefix=""):
        active = here in routes or bool(prefix and match.namespace == prefix)
        return {"label": label, "icon": icon, "url": url, "active": active}

    plan = [item("Visão geral", "layout-dashboard", own("detail"), ("workprojects", "detail")),
            item("Objetivos e escopo", "target", own("objectives"), ("workprojects", "objectives"))]
    if workspace.epics_enabled:
        epic_urls = [("epics", n) for n in ("list", "detail", "create", "update")]
        plan += [item("Épicos e macros", "stack-2", scoped("epics:list"), *epic_urls),
                 item("Roadmap", "route", scoped("epics:roadmap"), ("epics", "roadmap"))]
    management = [item("Anotações", "notes", scoped("dashboard:project_notes"), ("dashboard", "project_notes"))]
    if workspace.finance_enabled:
        management.insert(0, item("Financeiro", "coin", scoped("finance:dashboard"), prefix="finance"))
    return [
        {"label": "Planejamento", "items": plan},
        {"label": "Execução", "items": [
            item("Tarefas", "list-check", scoped("dashboard:project_tasks"), ("dashboard", "project_tasks"),
                 ("tasks", "detail"), ("tasks", "create"), ("tasks", "update")),
            item("Kanban", "layout-kanban", scoped("dashboard:project_kanban"), ("dashboard", "project_kanban")),
            item("Calendário", "calendar", scoped("dashboard:project_calendar"), ("dashboard", "project_calendar")),
            item("Reuniões", "users", scoped("meetings:list"), prefix="meetings")]},
        {"label": "Gestão", "items": management},
        {"label": "Configurações", "items": [
            item("Configurações do projeto", "settings", own("update"), ("workprojects", "update")),
            item("Voltar ao workspace", "arrow-left",
                 f'{workspace.get_absolute_url()}?{project_context.PARAM}={project_context.ALL}'),
            item("Voltar ao Workspace Global", "home", reverse("dashboard:home"))]},
    ]


def _project_selector(request, workspace, selected):
    """Dados da barra contextual (seletor de projetos)."""
    from apps.workprojects.models import WorkProject

    projects = list(WorkProject.objects.for_user(request.user)
                    .filter(workspace=workspace, archived=False, status__in=project_context.OPEN_STATUSES)
                    .order_by("name"))
    if selected and selected not in projects:
        projects.append(selected)
    path = request.get_full_path()

    def url(value):
        return project_context.switch_url(workspace, path, value)

    return {
        "wp_current": selected,
        "wp_value": selected.pk if selected else project_context.ALL,
        "wp_options": [{"project": p, "url": url(p.pk), "active": p == selected} for p in projects],
        "wp_all_url": url(project_context.ALL),
        "wp_note": project_context.scope_note(request.resolver_match, selected),
    }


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
        selected = project_context.current_project(request, project)
        open_tasks_ws = project.tasks.exclude(status__in=("done", "canceled"))
        if selected:
            open_tasks_ws = open_tasks_ws.filter(work_project=selected)
        menu = _grouped_menu(project, request.path, open_tasks_ws.count())
        for group in menu:
            for item in group["items"]:
                if item["url"]:
                    item["url"] = project_context.with_project(item["url"], selected)
        ctx.update(_project_selector(request, project, selected))
        side = _side_project(request, project, selected)
        if side:
            ctx.update(side_project=side, project_menu=_project_menu(request, project, side))
        ctx.update(
            layout_template=PROJECT_LAYOUT, ws_project=project,
            ws_modules=[_module_item(m, project, request.path) for m in modules_for(project)],
            ws_menu=menu,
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
    open_tasks = Task.objects.for_user(user).exclude(status__in=("done", "canceled"))
    ctx["nav_inbox_count"] = open_tasks.filter(project__isnull=True, parent__isnull=True).count()
    ctx["nav_open_count"] = open_tasks.count()
    overdue = open_tasks.filter(due_date__lt=timezone.localdate())
    ctx["nav_overdue_count"] = overdue.count()
    ctx["nav_overdue"] = list(overdue.order_by("due_date")[:5])
    from apps.finance.services import notifications as finance_notifications
    ctx["fin_notifications"] = finance_notifications(user)
    return ctx
