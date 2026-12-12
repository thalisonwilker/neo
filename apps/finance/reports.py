"""Relatórios gerenciais (não são demonstrações contábeis ou fiscais)."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Q, Sum
from django.utils import timezone

from . import services as svc
from .models import ZERO, FinancialBudget, FinancialTransaction as Tx, Kind

DISCLAIMER = "Relatório gerencial para acompanhamento interno — não constitui demonstração contábil ou fiscal oficial."
REPORTS = [("receitas_despesas", "Receitas e despesas"), ("fluxo_caixa", "Fluxo de caixa"), ("resultado", "Resultado financeiro"),
           ("custos_projeto", "Custos por projeto"), ("custos_epico", "Custos por épico"), ("categorias", "Gastos por categoria"),
           ("orcamento", "Orçamento × realizado"), ("contas", "Contas a pagar e receber"), ("recorrentes", "Despesas recorrentes")]
M, T, P = "money", "text", "pct"


def build(user, kind, projects, start, end, currency, work_project=None):
    """Devolve {title, columns[(label, tipo)], rows, totals, currency}. Uma moeda por relatório."""
    projects = list(projects)
    fn = globals()["_" + kind]
    title = dict(REPORTS)[kind]
    cols, rows, totals = fn(user, projects, start, end, currency, work_project)
    return {"key": kind, "title": title, "columns": cols, "rows": rows, "totals": totals, "currency": currency,
            "disclaimer": DISCLAIMER, "start": start, "end": end, "projects": [p.name for p in projects]}


def _receitas_despesas(user, projects, start, end, cur, wp):
    rows = [[r["label"], r["income"], r["expense"], r["income"] - r["expense"]] for r in svc.monthly_series(
        user, projects, cur, months=max(1, min(36, ((end.year - start.year) * 12 + end.month - start.month) + 1)), today=end,
        work_project=wp)]
    tot = ["Total", sum((r[1] for r in rows), ZERO), sum((r[2] for r in rows), ZERO), sum((r[3] for r in rows), ZERO)]
    return [("Mês", T), ("Receitas", M), ("Despesas", M), ("Resultado", M)], rows, tot


def _fluxo_caixa(user, projects, start, end, cur, wp):
    cf = svc.cash_flow(user, projects, "month", start, end, cur, wp)
    rows = [[r["label"], r["opening"], r["in_real"], r["out_real"], r["closing"], r["in_plan"], r["out_plan"], r["projected"]] for r in cf["rows"]]
    tot = ["Total", cf["opening"], cf["in_real"], cf["out_real"], cf["closing"], cf["in_plan"], cf["out_plan"], cf["projected"]]
    return [("Período", T), ("Saldo inicial", M), ("Entradas realizadas", M), ("Saídas realizadas", M), ("Saldo final", M),
            ("Entradas previstas", M), ("Saídas previstas", M), ("Saldo projetado", M)], rows, tot


def _resultado(user, projects, start, end, cur, wp):
    ind = svc.indicators(user, projects, start, end, cur, work_project=wp)
    comp = Tx.objects.filter(owner=user, project__in=projects, currency=cur, competence_date__gte=start, competence_date__lte=end) \
        .exclude(status="canceled")
    if wp:
        comp = comp.filter(work_project=wp)
    c_inc = comp.filter(kind=Kind.INCOME).aggregate(s=Sum("planned_amount"))["s"] or ZERO
    c_exp = comp.filter(kind=Kind.EXPENSE).aggregate(s=Sum("planned_amount"))["s"] or ZERO
    rows = [["Receitas recebidas (caixa)", ind["received"]], ["Despesas pagas (caixa)", ind["paid"]],
            ["Resultado operacional (caixa)", ind["result"]], ["Aportes", ind["contributions"]], ["Retiradas", ind["withdrawals"]],
            ["Saldo financeiro", ind["balance"]], ["Receitas por competência (previstas)", c_inc],
            ["Despesas por competência (previstas)", c_exp], ["Resultado por competência", c_inc - c_exp]]
    return [("Indicador", T), ("Valor", M)], rows, None


def _custos_projeto(user, projects, start, end, cur, wp):
    rows = []
    for p in projects:
        ind = svc.indicators(user, [p], start, end, cur, work_project=wp)
        rows.append([p.name, ind["received"], ind["paid"], ind["payable"], ind["result"]])
    tot = ["Total", *[sum((r[i] for r in rows), ZERO) for i in range(1, 5)]]
    return [("Projeto", T), ("Receitas", M), ("Custo realizado", M), ("A pagar", M), ("Resultado", M)], rows, tot


def _custos_epico(user, projects, start, end, cur, wp):
    rows = []
    for p in projects:
        for c in svc.cost_by_epic(user, p, wp):
            rows.append([p.name, f"{c['epic'].code} {c['epic'].name}", c["cost"], c["committed"], c["cost"] + c["committed"]])
    tot = ["Total", "", *[sum((r[i] for r in rows), ZERO) for i in range(2, 5)]]
    return [("Projeto", T), ("Épico", T), ("Custo realizado", M), ("Comprometido", M), ("Total", M)], rows, tot


def _categorias(user, projects, start, end, cur, wp):
    rows = []
    items = svc.by_category(user, projects, cur, "expense", start, end, wp)
    total = sum((c["total"] for c in items), ZERO)
    for c in items:
        rows.append([c["name"], c["total"], (c["total"] * 100 / total).quantize(Decimal("0.1")) if total else ZERO])
    return [("Categoria", T), ("Gasto realizado", M), ("% do total", P)], rows, ["Total", total, Decimal("100.0") if total else ZERO]


def _orcamento(user, projects, start, end, cur, wp):
    rows = []
    budgets = FinancialBudget.objects.filter(owner=user, project__in=projects, currency=cur, status="active",
                                             start_date__lte=end, end_date__gte=start)
    if wp:
        budgets = budgets.filter(work_project=wp)
    for b in budgets.select_related("project", "category", "epic"):
        s = svc.budget_status(b)
        scope = " / ".join(x for x in (b.category and b.category.name, b.epic and b.epic.name) if x) or "Projeto"
        rows.append([b.project.name, b.name, scope, b.amount, s["realized"], s["committed"], s["available"], s["pct"]])
    return [("Projeto", T), ("Orçamento", T), ("Escopo", T), ("Limite", M), ("Realizado", M), ("Comprometido", M),
            ("Disponível", M), ("% usado", P)], rows, None


def _contas(user, projects, start, end, cur, wp):
    qs = svc.open_transactions(user, projects=projects, currency=cur, work_project=wp).filter(kind__in=("income", "expense")).select_related("project", "category") \
        .order_by("due_date")
    rows = [[t.project.name, "A receber" if t.kind == "income" else "A pagar", t.title, t.due_date, t.planned_amount, t.settled_amount,
             t.remaining, "Atrasado" if t.is_overdue else t.get_status_display()] for t in qs]
    return [("Projeto", T), ("Tipo", T), ("Descrição", T), ("Vencimento", "date"), ("Total", M), ("Liquidado", M), ("Restante", M),
            ("Situação", T)], rows, None


def _recorrentes(user, projects, start, end, cur, wp):
    from .models import FinancialRecurrence
    factor = {"weekly": Decimal("4.33"), "monthly": Decimal(1), "quarterly": Decimal(1) / 3, "semiannual": Decimal(1) / 6, "annual": Decimal(1) / 12}
    rows = []
    recurrences = FinancialRecurrence.objects.filter(owner=user, project__in=projects, currency=cur, kind="expense", active=True)
    if wp:
        recurrences = recurrences.filter(work_project=wp)
    for r in recurrences.select_related("project"):
        monthly = (r.amount * factor.get(r.frequency, Decimal(30) / (r.interval_days or 30))).quantize(Decimal("0.01"))
        rows.append([r.project.name, r.title, r.get_frequency_display(), r.amount, monthly, "Sim" if r.is_subscription else "Não"])
    tot = ["Total mensal equivalente", "", "", "", sum((r[4] for r in rows), ZERO), ""]
    return [("Projeto", T), ("Despesa", T), ("Frequência", T), ("Valor", M), ("Equivalente mensal", M), ("Assinatura", T)], rows, tot


def default_range():
    today = timezone.localdate()
    return svc.add_months(today.replace(day=1), -5), svc.add_months(today.replace(day=1), 1) - timedelta(days=1)
