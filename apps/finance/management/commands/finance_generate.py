from django.core.management.base import BaseCommand

from apps.finance import services as svc
from apps.finance.models import FinancialRecurrence


class Command(BaseCommand):
    help = "Gera as próximas ocorrências das recorrências financeiras ativas (idempotente; pode rodar via cron)."

    def handle(self, *args, **opts):
        n = sum(svc.ensure_occurrences(r) for r in FinancialRecurrence.objects.filter(active=True, project__finance_enabled=True))
        self.stdout.write(f"{n} ocorrência(s) criada(s).")
