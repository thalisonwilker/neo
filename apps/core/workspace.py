"""Acesso comum a um Workspace (legado `projects.Project`) do usuário nas views dos módulos internos."""
from django.shortcuts import get_object_or_404

from apps.projects.models import Project


def get_workspace(request, workspace_pk):
    return get_object_or_404(Project.objects.select_related("type"), pk=workspace_pk, owner=request.user)
