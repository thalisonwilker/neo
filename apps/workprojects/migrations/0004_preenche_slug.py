from django.db import migrations

from apps.workprojects.models import unique_slug


def fill(apps, schema_editor):
    model = apps.get_model("workprojects", "WorkProject")
    for p in model.objects.filter(slug="").order_by("pk"):
        p.slug = unique_slug(p.workspace_id, p.name, p.pk, model=model)
        p.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [("workprojects", "0003_campos_do_projeto")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
