"""Liga ao projeto os registros antigos cujo vínculo é inequívoco (pelas tarefas); o resto fica no workspace."""
from django.db import migrations


def forward(apps, schema_editor):
    Epic = apps.get_model("epics", "Epic")
    for epic in Epic.objects.filter(work_project__isnull=True):
        linked = set(apps.get_model("tasks", "Task").objects.filter(epic=epic, work_project__workspace=epic.project_id)
                     .values_list("work_project_id", flat=True))
        if len(linked) == 1:
            Epic.objects.filter(pk=epic.pk).update(work_project_id=linked.pop())
    for app, model, parents in (("epics", "Milestone", ("epic",)), ("notes", "Note", ("task", "epic")),
                                ("finance", "FinancialTransaction", ("task", "epic"))):
        Model = apps.get_model(app, model)
        for parent in parents:  # a tarefa prevalece sobre o épico
            for obj in Model.objects.filter(work_project__isnull=True, **{f"{parent}__work_project__isnull": False}) \
                    .select_related(parent):
                Model.objects.filter(pk=obj.pk).update(work_project_id=getattr(obj, parent).work_project_id)


class Migration(migrations.Migration):
    dependencies = [
        ("workprojects", "0005_slug_unico"),
        ("epics", "0002_epic_work_project_milestone_work_project"),
        ("notes", "0004_note_work_project"),
        ("calendar_app", "0005_event_work_project"),
        ("finance", "0002_financialbudget_work_project_and_more"),
    ]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
