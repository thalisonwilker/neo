"""Contexto de projeto dentro de um workspace (spec 006): único ponto de resolução e validação.

A URL (`?wp=<id>|todos`) tem prioridade; sem ela vale a última escolha da sessão, por workspace.
Projeto inexistente, arquivado, de outro dono ou de outro workspace equivale a "todos os projetos".
"""
from urllib.parse import urlsplit

from django.http import QueryDict
from django.urls import Resolver404, resolve, reverse

from .models import WorkProject

PARAM = "wp"
ALL = "todos"
SESSION_KEY = "neo_project_context"
OPEN_STATUSES = tuple(s for s in WorkProject.Status.values if s not in WorkProject.CLOSED_STATUSES)
INACTIVE_STATUSES = ("idea", "planned", "paused", "blocked")
_UNLINKED = "não têm vínculo com projetos: exibindo dados do workspace inteiro."
# telas do financeiro que são configuração do workspace, comum a todos os projetos
_SHARED_FINANCE = ("categories", "category_create", "category_edit", "accounts", "account_create", "account_edit", "settings")


def find_project(user, workspace, value):
    """Projeto selecionável do usuário neste workspace, ou None. Nunca confia só no id recebido."""
    value = str(value or "")
    if workspace is None or not value.isdecimal():
        return None
    return WorkProject.objects.for_user(user).filter(pk=value, workspace=workspace, archived=False).first()


def current_project(request, workspace):
    """Projeto em contexto (None = todos). Memoriza na requisição e, em GET, na sessão."""
    cache = request.__dict__.setdefault("_neo_project", {})
    if workspace.pk in cache:
        return cache[workspace.pk]
    store = dict(request.session.get(SESSION_KEY, {}))
    key = str(workspace.pk)
    match = request.resolver_match
    own_page = bool(match and match.namespace == "workprojects" and "pk" in match.kwargs)
    value = match.kwargs["pk"] if own_page else request.GET.get(PARAM) or store.get(key)
    project = find_project(request.user, workspace, value)
    # A página de um projeto arquivado não apaga a escolha anterior.
    if request.method == "GET" and not (own_page and project is None):
        previous = store.get(key)
        if project:
            store[key] = project.pk
        else:
            store.pop(key, None)
        if store.get(key) != previous:
            request.session[SESSION_KEY] = store
    cache[workspace.pk] = project
    return project


def with_project(url, project):
    """Acrescenta o contexto a um link interno."""
    if not project:
        return url
    return f"{url}{'&' if '?' in url else '?'}{PARAM}={project.pk}"


def switch_url(workspace, full_path, value):
    """Para onde ir ao escolher `value` (id ou "todos") estando em `full_path`."""
    parts = urlsplit(full_path)
    path, params = parts.path, QueryDict(parts.query, mutable=True)
    for name in (PARAM, "page", "work_project", "epico", "tag", "responsavel"):
        params.pop(name, None)
    try:
        match = resolve(path)
        namespace, name = match.namespace, match.url_name
    except Resolver404:
        namespace, name = "", ""
    # Páginas de um registro específico não fazem sentido em outro projeto.
    if namespace == "workprojects" and name in ("detail", "update", "objectives"):
        path = (reverse("workprojects:list", args=[workspace.pk]) if value == ALL
                else reverse(f"workprojects:{name}", args=[workspace.pk, value]))
        params = QueryDict(mutable=True)
    elif namespace == "epics" and "pk" in match.kwargs:  # status são do workspace; o épico é do projeto
        path, params = reverse("epics:list", args=[workspace.pk]), QueryDict(mutable=True)
    elif namespace == "epics" and name == "milestone_edit":
        path, params = reverse("epics:milestones", args=[workspace.pk]), QueryDict(mutable=True)
    elif namespace == "finance" and name in ("tx_detail", "tx_edit", "budget_edit"):
        target = "finance:budgets" if name == "budget_edit" else "finance:tx_list"
        path, params = reverse(target, args=[workspace.pk]), QueryDict(mutable=True)
    elif namespace == "meetings" and name in ("detail", "update"):
        path, params = reverse("meetings:list", args=[workspace.pk]), QueryDict(mutable=True)
    elif namespace == "tasks" and name in ("detail", "update", "delete"):
        path, params = reverse("dashboard:project_tasks", args=[workspace.pk]), QueryDict(mutable=True)
    params[PARAM] = str(value)
    return f"{path}?{params.urlencode()}"


def scope_note(match, project):
    """Aviso para páginas que não filtram pelo projeto selecionado."""
    if not project or not match:
        return ""
    if match.namespace == "finance":
        return ("Categorias, contas e configurações são do workspace e valem para todos os projetos."
                if match.url_name in _SHARED_FINANCE else "")
    return {
        ("dashboard", "project_goals"): f"Metas {_UNLINKED}",
        ("dashboard", "project_activities"): f"Atividades {_UNLINKED}",
        ("projects", "detail"): "Tarefas, produtividade e financeiro são do projeto selecionado; os cards de "
                                "projetos são do workspace inteiro.",
    }.get((match.namespace, match.url_name), "")
