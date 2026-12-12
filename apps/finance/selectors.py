"""Consultas reutilizáveis (listas, filtros e resumos) — sem regras de negócio."""
from datetime import timedelta

from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.utils import timezone

from . import services as svc
from .models import FinancialAccount, FinancialTransaction as Tx, Kind, Status

LIST_RELATED = ("category", "account", "epic", "task", "project", "refund_of")


def base(user, project=None, work_project=None):
    qs = Tx.objects.filter(owner=user).select_related(*LIST_RELATED)
    if work_project:
        qs = qs.filter(work_project=work_project)
    return qs.filter(project=project) if project else qs


def filtered(user, project, g, kinds=None, work_project=None):
    """Filtros da tela de movimentações (GET): período, categoria, status, épico, tipo e busca."""
    qs = base(user, project, work_project).annotate(ref_date=Coalesce("due_date", "competence_date"))
    if kinds:
        qs = qs.filter(kind__in=kinds)
    elif g.get("tipo") in Kind.values:
        qs = qs.filter(kind=g["tipo"])
    period = g.get("periodo", "mes")
    start, end = svc.period_bounds(period)
    if g.get("de") or g.get("ate"):
        start, end = g.get("de") or None, g.get("ate") or None
    if start:
        qs = qs.filter(ref_date__gte=start)
    if end:
        qs = qs.filter(ref_date__lte=end)
    if g.get("categoria", "").isdigit():
        qs = qs.filter(category_id__in=svc.category_ids(project.finance_categories.filter(pk=g["categoria"]).first()))
    if g.get("epico", "").isdigit():
        qs = qs.annotate(eff=Coalesce("task__epic_id", "epic_id")).filter(eff=g["epico"])
    st = g.get("status", "")
    today = timezone.localdate()
    if st == "atrasado":
        qs = qs.exclude(status__in=(Status.CANCELED, Status.SETTLED)).filter(due_date__lt=today)
    elif st in Status.values:
        qs = qs.filter(status=st)
    if g.get("q"):
        qs = qs.filter(Q(title__icontains=g["q"]) | Q(counterparty__icontains=g["q"]))
    return qs.order_by("-ref_date", "-id")


OBLIGATION_FILTERS = [("abertas", "Em aberto"), ("hoje", "Hoje"), ("7d", "Próximos 7 dias"), ("30d", "Próximos 30 dias"),
                      ("atrasados", "Atrasados"), ("parciais", "Parcialmente liquidados"), ("liquidados", "Liquidados")]


def obligations(user, project, inflow, flt, work_project=None):
    """Contas a receber (inflow=True) ou a pagar: valor total, liquidado e restante."""
    kind = Kind.INCOME if inflow else Kind.EXPENSE
    qs = base(user, project, work_project).filter(kind=kind).exclude(status=Status.CANCELED)
    today = timezone.localdate()
    if flt == "liquidados":
        return qs.filter(status=Status.SETTLED).order_by("-due_date")
    qs = qs.exclude(status=Status.SETTLED)
    if flt == "hoje":
        qs = qs.filter(due_date=today)
    elif flt == "7d":
        qs = qs.filter(due_date__gte=today, due_date__lte=today + timedelta(days=7))
    elif flt == "30d":
        qs = qs.filter(due_date__gte=today, due_date__lte=today + timedelta(days=30))
    elif flt == "atrasados":
        qs = qs.filter(due_date__lt=today)
    elif flt == "parciais":
        qs = qs.filter(status=Status.PARTIAL)
    return qs.order_by(F("due_date").asc(nulls_last=True), "id")


def accounts_for(user, project):
    """Contas do usuário autorizadas para o projeto (sem restrição = todos os projetos)."""
    return FinancialAccount.objects.filter(owner=user, active=True).filter(Q(projects__isnull=True) | Q(projects=project)).distinct()


def recent(user, project, n=6, work_project=None):
    return base(user, project, work_project).exclude(status=Status.CANCELED).order_by("-updated_at")[:n]


def upcoming(user, project, n=6, work_project=None):
    today = timezone.localdate()
    qs = svc.open_transactions(user, projects=[project], work_project=work_project).select_related("category")
    return qs.filter(due_date__gte=today).order_by("due_date")[:n]


def overdue(user, project, n=6, work_project=None):
    qs = svc.open_transactions(user, projects=[project], work_project=work_project).select_related("category")
    return qs.filter(due_date__lt=timezone.localdate()).order_by("due_date")[:n]


def recurring(user, project, work_project=None):
    qs = project.finance_recurrences.filter(owner=user)
    if work_project:
        qs = qs.filter(work_project=work_project)
    return qs.order_by("-active", "title")
