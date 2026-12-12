"""Vínculo de registros do workspace (épicos, marcos, anotações, eventos, financeiro) com um projeto."""
from django.db import models
from django.db.models import Q


def work_project_field(related_name):
    return models.ForeignKey("workprojects.WorkProject", verbose_name="projeto", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name=related_name)


def restrict_work_project(form, workspace=None):
    """Limita o campo `work_project` do formulário aos projetos do usuário (e do workspace, se houver)."""
    from .models import WorkProject

    field = form.fields["work_project"]
    qs = WorkProject.objects.filter(Q(archived=False) | Q(pk=form.instance.work_project_id), owner=form.user)
    field.queryset = (qs.filter(workspace=workspace) if workspace is not None else qs).order_by("name")
    field.required = False
    field.label = "Projeto"
    field.empty_label = "Nenhum (só no workspace)"
    field.widget.attrs["class"] = "form-select"
