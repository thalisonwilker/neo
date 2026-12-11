from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.notes.models import Note
from apps.projects.models import Project
from apps.tasks.models import Task


@require_GET
def search(request):
    q = request.GET.get("q", "").strip()
    ctx = {"q": q, "projects": [], "tasks": [], "notes": []}
    if q:
        u = request.user
        ctx["projects"] = Project.objects.for_user(u).filter(Q(name__icontains=q) | Q(description__icontains=q))[:20]
        ctx["tasks"] = Task.objects.for_user(u).filter(Q(title__icontains=q) | Q(description__icontains=q))[:20]
        ctx["notes"] = Note.objects.for_user(u).filter(Q(title__icontains=q) | Q(body__icontains=q))[:20]
    return render(request, "core/search.html", ctx)


def design_system(request):
    """UI Gallery: referência visual dos componentes (somente staff ou DEBUG; dados apenas demonstrativos)."""
    from django.conf import settings
    from django.core.exceptions import PermissionDenied

    if not (settings.DEBUG or request.user.is_staff):
        raise PermissionDenied
    return render(request, "design_system/index.html", {"colors": [
        ("--neo-bg", "Background"), ("--neo-sidebar", "Sidebar"), ("--neo-card", "Superfície / card"), ("--neo-border", "Borda"),
        ("--neo-text", "Texto principal"), ("--neo-muted", "Texto secundário"), ("--neo-primary", "Primária (informação geral)"),
        ("--neo-success", "Sucesso / receitas"), ("--neo-warning", "Atenção / previsões"), ("--neo-danger", "Erro / despesas"),
        ("--neo-purple", "Épicos e aportes"), ("--neo-cyan", "Informação")],
        "spaces": [4, 8, 12, 16, 20, 24, 32, 40, 48]})


def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)


def error_500(request):
    return render(request, "errors/500.html", status=500)


def markdown_preview(request):
    """Pré-visualização de Markdown (sanitizado) para o editor."""
    from django.http import HttpResponse
    from django.views.decorators.http import require_POST
    from apps.core.templatetags.neo import markdown_safe

    @require_POST
    def inner(req):
        html = markdown_safe(req.POST.get("text", ""))
        return HttpResponse(html or '<span class="neo-text-muted">Nada para visualizar.</span>')
    return inner(request)
