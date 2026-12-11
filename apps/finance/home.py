"""Widget financeiro opcional da Home global (só projetos do usuário com o módulo habilitado)."""
from datetime import timedelta

from django.utils import timezone

from apps.projects.models import Project, ProjectType

from . import services as svc
from .models import FinancialBudget, FinancialCategory

PERIODS = [("mes", "Este mês"), ("mes_anterior", "Mês anterior"), ("trimestre", "Trimestre"), ("ano", "Ano"), ("30d", "30 dias"), ("tudo", "Tudo")]


def home_widget(user, g):
    allp = list(Project.objects.filter(owner=user, finance_enabled=True).select_related("type"))
    if not allp:
        return None
    pref = svc.preferences(user)
    sel = allp
    if g.get("fin_projeto", "").isdigit():
        sel = [p for p in sel if p.pk == int(g["fin_projeto"])] or allp
    if g.get("fin_tipo", "").isdigit():
        sel = [p for p in sel if p.type_id == int(g["fin_tipo"])] or []
    currencies = sorted({p.finance_currency for p in allp})
    cur = g.get("fin_moeda") if g.get("fin_moeda") in currencies else currencies[0]
    sel = [p for p in sel if p.finance_currency == cur]
    period = g.get("fin_periodo", "mes")
    start, end = svc.period_bounds(period)
    cat_ids = None
    if g.get("fin_categoria"):
        cat_ids = list(FinancialCategory.objects.filter(owner=user, project__in=sel, name=g["fin_categoria"]).values_list("pk", flat=True)) or [0]
    today = timezone.localdate()
    ind = svc.indicators(user, sel, start, end, cur, cat_ids)
    per_project = []
    for p in sel:
        i = svc.indicators(user, [p], start, end, cur, cat_ids)
        per_project.append({"project": p, "cost": i["paid"]})
    per_project.sort(key=lambda x: -x["cost"])
    exceeded = []
    for b in FinancialBudget.objects.filter(owner=user, project__in=sel, status="active", currency=cur,
                                            start_date__lte=today, end_date__gte=today).select_related("project"):
        s = svc.budget_status(b)
        if s["exceeded"]:
            exceeded.append(s)
    upcoming = list(svc.open_transactions(user, projects=sel, currency=cur).select_related("project")
                    .filter(due_date__gte=today, due_date__lte=today + timedelta(days=14)).order_by("due_date")[:5])
    names = sorted(set(FinancialCategory.objects.filter(owner=user, project__in=allp, active=True).values_list("name", flat=True)))
    return {"ind": ind, "cur": cur, "hide": pref.hide_values, "top_costs": [x for x in per_project if x["cost"] > 0][:3],
            "exceeded": exceeded, "upcoming": upcoming, "projects": allp, "types": ProjectType.objects.filter(owner=user, projects__in=allp).distinct(),
            "currencies": currencies, "category_names": names, "periods": PERIODS, "period": period, "sel": g}
