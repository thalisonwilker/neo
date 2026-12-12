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


def _item(label, icon, url=None, active=False, count=None):
    """Item de menu; sem `url` a página ainda não existe e aparece como "em breve"."""
    return {"label": label, "icon": icon, "url": url, "active": active, "count": count}


def _workspace_menu(request, project, open_count):
    """Menu do workspace (spec 008): lista curta, para decidir onde agir."""
    from django.urls import reverse

    match = request.resolver_match
    ns, name, pk = match.namespace, match.url_name, project.pk

    def dash(route):
        return reverse(f"dashboard:{route}", args=[pk])

    items = [
        _item("Visão geral", "layout-dashboard", reverse("projects:detail", args=[pk]),
              (ns == "projects" and name == "detail") or name in ("project_goals", "project_activities")),
        _item("Projetos", "folders", reverse("workprojects:list", args=[pk]), ns in ("workprojects", "epics")),
        _item("Tarefas", "list-check", dash("project_tasks"),
              ns == "tasks" or name in ("project_tasks", "project_kanban"), open_count),
        _item("Calendário", "calendar", dash("project_calendar"), name == "project_calendar"),
        _item("Reuniões", "users", reverse("meetings:list", args=[pk]), ns == "meetings"),
    ]
    if project.finance_enabled:
        items.append(_item("Financeiro", "coin", reverse("finance:dashboard", args=[pk]), ns == "finance"))
    items.append(_item("Anotações", "notes", dash("project_notes"), name == "project_notes"))
    return items


def _workspace_views(request, project):
    """Abas Lista/Roadmap/Épicos da seção Projetos, sempre na visão de todos os projetos."""
    from django.urls import reverse

    if not project.epics_enabled:
        return {}
    match = request.resolver_match
    current = "lista"
    if match.namespace == "epics":
        current = "roadmap" if match.url_name == "roadmap" or request.GET.get("vista") == "roadmap" else "epics"
    query = f"?{project_context.PARAM}={project_context.ALL}"
    views = [("lista", "Lista", "workprojects:list"), ("roadmap", "Roadmap", "epics:roadmap"),
             ("epics", project.epic_plural, "epics:list")]
    return {"ws_view": current,
            "ws_views": [(key, label, reverse(route, args=[project.pk]) + query) for key, label, route in views]}


def _side_project(request, workspace, selected):
    """Projeto cuja sidebar é exibida: o da própria página (mesmo arquivado) ou o selecionado."""
    from apps.workprojects.models import WorkProject

    match = request.resolver_match
    if match.namespace == "workprojects" and "pk" in match.kwargs:
        return WorkProject.objects.for_user(request.user).filter(pk=match.kwargs["pk"], workspace=workspace).first()
    return selected


def _project_menu(request, workspace, project):
    """Menu do projeto (spec 008), por grupos."""
    from django.urls import reverse

    match = request.resolver_match
    ns, name = match.namespace, match.url_name
    wpk, pk = workspace.pk, project.pk

    def own(route):
        return reverse(f"workprojects:{route}", args=[wpk, pk])

    def scoped(route):
        return project_context.with_project(reverse(route, args=[wpk]), project)

    def soon(*items):
        return [_item(label, icon) for label, icon in items]

    roadmap = ns == "epics" and (name == "roadmap" or name.startswith("milestone"))
    delivery = [_item("Objetivos", "target", own("objectives"), ns == "workprojects" and name == "objectives")]
    if workspace.epics_enabled:
        delivery += [_item("Épicos", "stack-2", scoped("epics:list"), ns == "epics" and not roadmap),
                     _item("Roadmap", "route", scoped("epics:roadmap"), roadmap)]

    pending = project.tasks.exclude(status__in=("done", "canceled")).count()

    groups = [
        ("Execução", [
            _item("Visão geral", "layout-dashboard", own("detail"), ns == "workprojects" and name == "detail"),
            _item("Calendário", "calendar", scoped("dashboard:project_calendar"), name == "project_calendar"),
            _item("Tarefas", "list-check", scoped("dashboard:project_tasks"),
                  ns == "tasks" or name in ("project_tasks", "project_kanban"), pending),
            _item("Reuniões", "users", scoped("meetings:list"), ns == "meetings"),
            _item("Anotações", "notes", scoped("dashboard:project_notes"), name == "project_notes")]),
        ("Entrega", delivery),
        ("Git", soon(("Visão geral", "brand-git"), ("Commits", "git-commit"), ("Branches", "git-branch"),
                     ("PRs", "git-pull-request"))),
    ]
    if workspace.finance_enabled:
        finance = ns == "finance"
        groups.append(("Financeiro", [
            _item("Resumo", "chart-pie", scoped("finance:dashboard"), finance and name not in ("incomes", "expenses")),
            _item("Receitas", "arrow-down-circle", scoped("finance:incomes"), finance and name == "incomes"),
            _item("Despesas", "arrow-up-circle", scoped("finance:expenses"), finance and name == "expenses")]))
    groups += [
        ("IA", soon(("Agentes", "robot"), ("Skills", "sparkles"), ("Workflows", "git-merge"),
                    ("Automações", "bolt"))),
        ("Integrações", soon(("Gerenciador de tarefas", "plug-connected"), ("Agenda", "calendar-event"))),
        ("", [_item("Configurações do projeto", "settings", own("update"), ns == "workprojects" and name == "update"),
              _item("Início", "home", reverse("dashboard:home"))]),
    ]
    return [{"label": label, "items": items} for label, items in groups]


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
        ctx.update(_project_selector(request, project, selected))
        side = _side_project(request, project, selected)
        if side:
            back = f"{project.get_absolute_url()}?{project_context.PARAM}={project_context.ALL}"
            ctx.update(side_project=side, project_menu=_project_menu(request, project, side), ws_back_url=back)
        ctx.update(_workspace_views(request, project))
        ctx.update(
            layout_template=PROJECT_LAYOUT, ws_project=project,
            ws_modules=[_module_item(m, project, request.path) for m in modules_for(project)],
            ws_menu=_workspace_menu(request, project, open_tasks_ws.count()),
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
