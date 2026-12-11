import json

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.finance import backup
from apps.projects.models import Project


class Command(BaseCommand):
    help = "Exporta (--out) ou restaura (--restore) os dados financeiros de um projeto de um usuário."

    def add_arguments(self, p):
        p.add_argument("--user", required=True)
        p.add_argument("--project", type=int, required=True)
        p.add_argument("--out")
        p.add_argument("--restore")

    def handle(self, *a, **o):
        user = get_user_model().objects.filter(username=o["user"]).first()
        project = Project.objects.filter(pk=o["project"], owner=user).first() if user else None
        if not project:
            raise CommandError("Usuário ou projeto não encontrado.")
        if o["restore"]:
            with open(o["restore"], encoding="utf-8") as fh:
                self.stdout.write(str(backup.restore_project(user, project, json.load(fh))))
        elif o["out"]:
            with open(o["out"], "w", encoding="utf-8") as fh:
                json.dump(backup.export_project(user, project), fh, ensure_ascii=False)
            self.stdout.write("ok")
        else:
            raise CommandError("Informe --out ou --restore.")
