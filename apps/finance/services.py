"""Regras financeiras centralizadas. Tudo em Decimal; transações atômicas; nada de float.

Definições (spec 004):
- receitas/despesas realizadas = liquidações operacionais (regime de caixa), líquidas de estornos;
- resultado = receitas − despesas operacionais; aportes/retiradas ficam fora do resultado mas entram no saldo;
- transferências nunca entram em resultado nem no saldo do projeto;
- canceladas e liquidações revertidas não contam.
"""
import calendar
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Case, DecimalField, F, Q, Sum, Value, When
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.core.models import log_activity
from apps.projects.modules import normalize

from .models import (ZERO, FinancialAccount, FinancialBudget, FinancialCategory, FinancialChange,
                     FinancialInstallment, FinancialRecurrence, FinancialSettlement, FinancialTransaction as Tx,
                     Frequency, Kind, Status)

CENT = Decimal("0.01")
DEC = DecimalField(max_digits=16, decimal_places=2)


def D(value):
    """Converte para Decimal de 2 casas; aceita 'R$ 1.234,56'."""
    if isinstance(value, Decimal):
        return value.quantize(CENT, ROUND_HALF_UP)
    if value is None or value == "":
        return ZERO
    if isinstance(value, float):
        raise TypeError("Valores monetários não podem ser float.")
    s = str(value).replace("R$", "").replace("US$", "").replace("€", "").strip()
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s).quantize(CENT, ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValidationError(f"Valor inválido: {value!r}.") from exc


# ======================================================================
# Categorias iniciais por tipo de projeto
# ======================================================================
_BUSINESS = [("Prestação de serviços", "income", "#10B981", "briefcase"), ("Venda de produtos", "income", "#22C55E", "shopping-cart"),
             ("Assinaturas (receita)", "income", "#34D399", "repeat"), ("Patrocínios", "income", "#2DD4BF", "heart-handshake"),
             ("Monetização", "income", "#4ADE80", "coin"), ("Comissões", "income", "#86EFAC", "percentage"),
             ("Infraestrutura", "expense", "#EF4444", "server"), ("Hospedagem", "expense", "#F87171", "cloud"),
             ("Domínios", "expense", "#FB7185", "world"), ("Ferramentas", "expense", "#F97316", "tools"),
             ("Assinaturas", "expense", "#FB923C", "repeat"), ("Marketing", "expense", "#F43F5E", "speakerphone"),
             ("Equipamentos", "expense", "#E11D48", "device-laptop"), ("Serviços contratados", "expense", "#DC2626", "users")]
_PERSONAL = [("Renda", "income", "#10B981", "coin"), ("Outras entradas", "income", "#22C55E", "plus"),
             ("Materiais", "expense", "#EF4444", "box"), ("Equipamentos", "expense", "#F87171", "device-laptop"),
             ("Alimentação", "expense", "#F97316", "tools-kitchen-2"), ("Transporte", "expense", "#FB923C", "car"),
             ("Lazer", "expense", "#F43F5E", "ticket"), ("Assinaturas", "expense", "#E11D48", "repeat"), ("Outros", "expense", "#DC2626", "dots")]
_STUDY = [("Bolsas e auxílios", "income", "#10B981", "school"), ("Cursos", "expense", "#EF4444", "certificate"),
          ("Livros e materiais", "expense", "#F87171", "books"), ("Equipamentos", "expense", "#F97316", "device-laptop"),
          ("Assinaturas", "expense", "#FB923C", "repeat"), ("Transporte", "expense", "#F43F5E", "bus")]
_RESEARCH = [("Bolsas e auxílios", "income", "#10B981", "school"), ("Financiamento", "income", "#22C55E", "building-bank"),
             ("Equipamentos", "expense", "#EF4444", "microscope"), ("Materiais", "expense", "#F87171", "flask"),
             ("Serviços contratados", "expense", "#F97316", "users"), ("Viagens", "expense", "#FB923C", "plane"),
             ("Publicações", "expense", "#F43F5E", "book")]
_TRAVEL = [("Reembolsos", "income", "#10B981", "arrow-back-up"), ("Hospedagem", "expense", "#EF4444", "bed"),
           ("Transporte", "expense", "#F87171", "plane"), ("Alimentação", "expense", "#F97316", "tools-kitchen-2"),
           ("Passeios", "expense", "#FB923C", "camera"), ("Documentos e seguros", "expense", "#F43F5E", "file-certificate"),
           ("Compras", "expense", "#E11D48", "shopping-bag")]
DEFAULT_CATEGORIES = [(("trabalho", "empreendedorismo", "software", "conteudo", "comunidade"), _BUSINESS),
                      (("estudos",), _STUDY), (("pesquisa",), _RESEARCH), (("viagens",), _TRAVEL),
                      (("pessoal", "hobby", "familia", "saude", "financas"), _PERSONAL)]


def default_categories_for(type_name):
    n = normalize(type_name)
    for keys, items in DEFAULT_CATEGORIES:
        if any(k in n for k in keys):
            return items
    return _PERSONAL


def ensure_categories(project):
    """Cria as categorias iniciais uma única vez por projeto (o usuário pode editá-las depois)."""
    if project.finance_categories.exists():
        return
    for name, kind, color, icon in default_categories_for(project.type.name):
        FinancialCategory.objects.get_or_create(project=project, name=name, defaults={
            "owner": project.owner, "kind": kind, "color": color, "icon": icon})


def category_ids(category):
    return [category.pk, *category.children.values_list("pk", flat=True)] if category else []


# ======================================================================
# Registro, edição, cancelamento e histórico
# ======================================================================
TRACKED = ("kind", "planned_amount", "currency", "due_date", "competence_date", "category", "status", "account",
           "to_account", "epic", "task", "milestone", "counterparty", "title", "work_project")


def _val(obj, field):
    if field in ("category", "account", "to_account", "epic", "task", "milestone", "work_project"):
        related = getattr(obj, field)
        return str(related) if related else ""
    v = getattr(obj, field)
    return "" if v is None else str(v)


def snapshot(tx):
    return {f: _val(tx, f) for f in TRACKED}


def _log_changes(tx, user, before, after):
    for f in TRACKED:
        if before.get(f) != after.get(f):
            FinancialChange.objects.create(owner=user, transaction=tx, field=f, old=before.get(f, "")[:200], new=after.get(f, "")[:200])


def refresh_status(tx):
    """Recalcula valor realizado e status a partir das liquidações ativas (idempotente)."""
    total = tx.settlements.filter(reversed_at__isnull=True).aggregate(s=Sum("amount"))["s"] or ZERO
    tx.settled_amount = total
    if tx.status != Status.CANCELED:
        if total >= tx.planned_amount:
            tx.status = Status.SETTLED
        elif total > 0:
            tx.status = Status.PARTIAL
        elif tx.status in (Status.SETTLED, Status.PARTIAL):
            tx.status = Status.PENDING
    tx.save(update_fields=["settled_amount", "status", "updated_at"])


def _check_budget_blocks(tx, previous_planned=ZERO):
    if tx.kind != Kind.EXPENSE or tx.status == Status.CANCELED:
        return
    day = tx.due_date or tx.competence_date
    for b in FinancialBudget.objects.filter(project=tx.project, status="active", block_on_exceed=True, currency=tx.currency,
                                            start_date__lte=day, end_date__gte=day):
        if b.category_id and (not tx.category_id or tx.category_id not in category_ids(b.category)):
            continue
        if b.epic_id and effective_epic_id(tx) != b.epic_id:
            continue
        if b.milestone_id and tx.milestone_id != b.milestone_id:
            continue
        if b.work_project_id and tx.work_project_id != b.work_project_id:
            continue
        s = budget_status(b)
        used = s["realized"] + s["committed"] - (previous_planned if tx.pk else ZERO) + tx.planned_amount
        if used > b.amount:
            raise ValidationError(f"O orçamento “{b.name}” (bloqueio ativo) seria excedido em {used - b.amount}.")


def effective_epic_id(tx):
    """Regra de consolidação: o épico da tarefa vinculada prevalece sobre o da movimentação (sem contar duas vezes)."""
    if tx.task_id and tx.task.epic_id:
        return tx.task.epic_id
    return tx.epic_id


@transaction.atomic
def save_transaction(tx, user, *, before=None):
    """Valida e grava uma movimentação (nova ou editada) com histórico e proteção de liquidadas."""
    tx.owner = user
    tx.planned_amount = D(tx.planned_amount)
    if tx.planned_amount <= 0:
        raise ValidationError({"planned_amount": "O valor deve ser maior que zero."})
    if tx.kind == Kind.TRANSFER:
        tx.category = None
    tx.full_clean(exclude=["uid", "description", "notes", "payment_method", "counterparty", "due_date", "category",
                           "account", "to_account", "epic", "task", "milestone", "recurrence", "installment",
                           "refund_of", "canceled_at", "external_id", "sequence"])
    tx.clean()
    if tx.kind == Kind.TRANSFER and tx.account_id and tx.account.currency != tx.currency:
        raise ValidationError({"account": "A moeda da conta difere da moeda da movimentação."})
    if tx.pk:
        old = Tx.objects.select_for_update().get(pk=tx.pk, owner=user)
        if old.settlements.filter(reversed_at__isnull=True).exists():
            for f in ("kind", "currency", "project_id"):
                if getattr(old, f) != getattr(tx, f):
                    raise ValidationError("Movimentação com liquidações não pode mudar de tipo, moeda ou projeto.")
            if tx.planned_amount < old.settled_amount:
                raise ValidationError({"planned_amount": f"O valor previsto não pode ficar abaixo do já liquidado ({old.settled_amount})."})
        before = before or snapshot(old)
        tx.settled_amount = old.settled_amount
        _check_budget_blocks(tx, previous_planned=old.planned_amount)
    else:
        _check_budget_blocks(tx)
    tx.save()
    if before is not None:
        refresh_status(tx)
        _log_changes(tx, user, before, snapshot(tx))
        log_activity(user, f"Movimentação atualizada: {tx.title}", tx.project, ref=tx)
    else:
        log_activity(user, f"Movimentação registrada: {tx.title}", tx.project, ref=tx)
    return tx


@transaction.atomic
def cancel_transaction(tx, user):
    tx = Tx.objects.select_for_update().get(pk=tx.pk, owner=user)
    if tx.settlements.filter(reversed_at__isnull=True).exists():
        raise ValidationError("A movimentação já tem liquidações: reverta-as ou registre um estorno em vez de cancelar.")
    if tx.status == Status.CANCELED:
        return tx
    before = snapshot(tx)
    tx.status = Status.CANCELED
    tx.canceled_at = timezone.now()
    tx.save(update_fields=["status", "canceled_at", "updated_at"])
    _log_changes(tx, user, before, snapshot(tx))
    log_activity(user, f"Movimentação cancelada: {tx.title}", tx.project, ref=tx)
    return tx


@transaction.atomic
def duplicate_transaction(tx, user):
    copy = Tx.objects.get(pk=tx.pk, owner=user)
    tags = list(copy.tags.all())
    copy.pk = None
    copy.uid = __import__("uuid").uuid4()
    copy.title = f"{tx.title} (cópia)"[:160]
    copy.status = Status.PENDING
    copy.settled_amount = ZERO
    copy.canceled_at = None
    copy.recurrence = copy.installment = None
    copy.sequence = None
    copy.refund_of = None if tx.kind == Kind.REFUND else None
    copy.external_id = ""
    copy.save()
    copy.tags.set(tags)
    log_activity(user, f"Movimentação duplicada: {tx.title}", tx.project, ref=copy)
    return copy


# ======================================================================
# Liquidações (pagamentos e recebimentos)
# ======================================================================
@transaction.atomic
def settle(tx, user, amount, day=None, account=None, method="", notes=""):
    tx = Tx.objects.select_for_update().select_related("project", "account", "refund_of").get(pk=tx.pk, owner=user)
    day = day or timezone.localdate()
    amount = D(amount)
    if tx.status == Status.CANCELED:
        raise ValidationError("Movimentação cancelada não pode ser liquidada.")
    if amount <= 0:
        raise ValidationError("Informe um valor maior que zero.")
    if amount > tx.remaining:
        raise ValidationError(f"O valor excede o restante a liquidar ({tx.remaining}).")
    if day > timezone.localdate():
        raise ValidationError("A data da liquidação não pode ser futura.")
    account = account or tx.account
    if account is not None:
        if account.owner_id != user.pk:
            raise ValidationError("Conta inválida.")
        if account.currency != tx.currency:
            raise ValidationError("A moeda da conta difere da moeda da movimentação.")
    s = FinancialSettlement.objects.create(owner=user, transaction=tx, amount=amount, date=day, account=account,
                                           payment_method=method or tx.payment_method, notes=notes)
    before_status = tx.status
    refresh_status(tx)
    FinancialChange.objects.create(owner=user, transaction=tx, field="liquidação", old="", new=str(amount),
                                   note=f"{day:%d/%m/%Y}")
    if before_status != tx.status:
        FinancialChange.objects.create(owner=user, transaction=tx, field="status", old=before_status, new=tx.status)
    log_activity(user, f"{'Recebimento' if tx.direction > 0 else 'Pagamento'} de {amount}: {tx.title}", tx.project, ref=tx)
    return s


@transaction.atomic
def reverse_settlement(settlement, user):
    s = FinancialSettlement.objects.select_for_update().select_related("transaction").get(pk=settlement.pk, owner=user)
    if s.reversed_at:
        raise ValidationError("Liquidação já revertida.")
    tx = Tx.objects.select_for_update().get(pk=s.transaction_id, owner=user)
    s.reversed_at = timezone.now()
    s.save(update_fields=["reversed_at", "updated_at"])
    refresh_status(tx)
    FinancialChange.objects.create(owner=user, transaction=tx, field="liquidação revertida", old=str(s.amount), new="")
    log_activity(user, f"Liquidação revertida: {tx.title}", tx.project, ref=tx)
    return tx


@transaction.atomic
def create_refund(tx, user, amount, day=None, account=None):
    """Estorno de uma receita/despesa já liquidada; cria a movimentação de estorno e a liquida."""
    tx = Tx.objects.select_for_update().get(pk=tx.pk, owner=user)
    amount = D(amount)
    if tx.kind not in (Kind.INCOME, Kind.EXPENSE):
        raise ValidationError("Só receitas e despesas podem ser estornadas.")
    already = tx.refunds.exclude(status=Status.CANCELED).aggregate(s=Sum("planned_amount"))["s"] or ZERO
    if amount <= 0 or amount + already > tx.settled_amount:
        raise ValidationError(f"O estorno não pode exceder o valor liquidado ({tx.settled_amount - already} disponível).")
    r = Tx(owner=user, project=tx.project, kind=Kind.REFUND, title=f"Estorno: {tx.title}"[:160], planned_amount=amount,
           currency=tx.currency, category=tx.category, due_date=day or timezone.localdate(), refund_of=tx,
           competence_date=day or timezone.localdate(), account=account or tx.account, epic=tx.epic, task=tx.task,
           milestone=tx.milestone, status=Status.PENDING, counterparty=tx.counterparty, work_project=tx.work_project)
    save_transaction(r, user)
    settle(r, user, amount, day, account or tx.account)
    return r


# ======================================================================
# Agregações (a única fonte dos indicadores)
# ======================================================================
CLASSES = ("income", "income_refund", "expense", "expense_refund", "contribution", "withdrawal")


def _classes(prefix=""):
    k, r = prefix + "kind", prefix + "refund_of__kind"
    return {"income": Q(**{k: "income"}), "income_refund": Q(**{k: "refund", r: "income"}),
            "expense": Q(**{k: "expense"}), "expense_refund": Q(**{k: "refund", r: "expense"}),
            "contribution": Q(**{k: "contribution"}), "withdrawal": Q(**{k: "withdrawal"})}


def _agg(qs, amount_expr, prefix=""):
    """Soma `amount_expr` por classe de movimentação em uma única consulta."""
    cl = _classes(prefix)
    res = qs.aggregate(**{name: Coalesce(Sum(Case(When(q, then=amount_expr), default=Value(ZERO), output_field=DEC)), Value(ZERO), output_field=DEC)
                          for name, q in cl.items()})
    return {k: D(v) for k, v in res.items()}


def _tx_filter(prefix="", projects=None, currency=None, category_ids_=None, epic_id=None, milestone_id=None,
               work_project=None):
    q = Q(**{prefix + "kind__in": [k for k in Kind.values if k != Kind.TRANSFER]}) & ~Q(**{prefix + "status": Status.CANCELED})
    if projects is not None:
        q &= Q(**{prefix + "project__in": projects})
    if currency:
        q &= Q(**{prefix + "currency": currency})
    if category_ids_:
        q &= Q(**{prefix + "category_id__in": category_ids_})
    if epic_id:
        q &= Q(**{prefix + "task__epic_id": epic_id}) | Q(**{prefix + "task__epic__isnull": True, prefix + "epic_id": epic_id})
    if milestone_id:
        q &= Q(**{prefix + "milestone_id": milestone_id})
    if work_project:
        q &= Q(**{prefix + "work_project": work_project})
    return q


def settlements(user, **flt):
    return FinancialSettlement.objects.filter(owner=user, reversed_at__isnull=True).filter(_tx_filter("transaction__", **flt))


def open_transactions(user, **flt):
    return Tx.objects.filter(owner=user).filter(_tx_filter("", **flt)).filter(settled_amount__lt=F("planned_amount"))


REMAINING = F("planned_amount") - F("settled_amount")


def realized(user, start=None, end=None, **flt):
    qs = settlements(user, **flt)
    if start:
        qs = qs.filter(date__gte=start)
    if end:
        qs = qs.filter(date__lte=end)
    a = _agg(qs, F("amount"), "transaction__")
    a["income_net"] = a["income"] - a["income_refund"]
    a["expense_net"] = a["expense"] - a["expense_refund"]
    a["inflow"] = a["income"] + a["contribution"] + a["expense_refund"]
    a["outflow"] = a["expense"] + a["withdrawal"] + a["income_refund"]
    return a


def pending(user, end=None, **flt):
    qs = open_transactions(user, **flt)
    if end:
        qs = qs.filter(Q(due_date__lte=end) | Q(due_date__isnull=True))
    a = _agg(qs, REMAINING)
    a["inflow"] = a["income"] + a["contribution"] + a["expense_refund"]
    a["outflow"] = a["expense"] + a["withdrawal"] + a["income_refund"]
    return a


def period_bounds(period, today=None):
    """Períodos nomeados usados em filtros: mes, mes_anterior, trimestre, ano, 30d, tudo."""
    today = today or timezone.localdate()
    if period == "mes_anterior":
        end = today.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end
    if period == "trimestre":
        m = 3 * ((today.month - 1) // 3) + 1
        start = date(today.year, m, 1)
        return start, add_months(start, 3) - timedelta(days=1)
    if period == "ano":
        return date(today.year, 1, 1), date(today.year, 12, 31)
    if period == "30d":
        return today - timedelta(days=29), today
    if period == "tudo":
        return None, None
    return today.replace(day=1), add_months(today.replace(day=1), 1) - timedelta(days=1)


def project_opening(projects, currency):
    return sum((D(p.finance_opening_balance) for p in projects if p.finance_currency == currency), ZERO)


def indicators(user, projects, start, end, currency, category=None, epic_id=None, work_project=None):
    """Indicadores do dashboard para um conjunto de projetos e UMA moeda."""
    projects = list(projects)
    flt = {"projects": projects, "currency": currency, "category_ids_": (category if isinstance(category, list) else category_ids(category)) or None, "epic_id": epic_id,
           "work_project": work_project}
    today = timezone.localdate()
    period = realized(user, start, end, **flt)
    upto = realized(user, None, min(end, today) if end else None, **flt)
    pend = pending(user, end, **flt)
    overdue = pending(user, today - timedelta(days=1), **flt)
    overdue_qs = open_transactions(user, **flt).filter(due_date__lt=today)
    od = _agg(overdue_qs, REMAINING)
    # saldo inicial é do workspace: dentro de um projeto, o saldo conta só as movimentações dele
    opening = ZERO if work_project else project_opening(projects, currency)
    balance = opening + upto["inflow"] - upto["outflow"]
    budgets = [b for b in FinancialBudget.objects.filter(owner=user, project__in=projects, status="active", currency=currency,
                                                         category__isnull=True, epic__isnull=True, milestone__isnull=True)
               if (not start or b.end_date >= start) and (not end or b.start_date <= end)
               and (not work_project or b.work_project_id == work_project.pk)]
    budget_total = sum((b.amount for b in budgets), ZERO) if budgets else None
    del overdue
    return {
        "currency": currency, "received": period["income_net"], "paid": period["expense_net"],
        "result": period["income_net"] - period["expense_net"], "contributions": period["contribution"],
        "withdrawals": period["withdrawal"], "balance": balance,
        "receivable": pend["income"], "payable": pend["expense"],
        "overdue_receivable": od["income"], "overdue_payable": od["expense"], "overdue_total": od["income"] + od["expense"],
        "projected_balance": balance + pend["inflow"] - pend["outflow"],
        "budget_total": budget_total,
        "budget_available": None if budget_total is None else budget_total - period["expense_net"],
        "budget_available_projected": None if budget_total is None else budget_total - period["expense_net"] - pend["expense"],
    }


def project_finance(user, project):
    """Acompanhamento do orçamento de um projeto (spec 007, FR-017), na moeda do workspace. Só informa, não bloqueia."""
    currency = project.workspace.finance_currency
    flt = {"projects": [project.workspace_id], "currency": currency, "work_project": project}
    real, pend = realized(user, **flt), pending(user, **flt)
    spent, top = real["expense_net"], project.budget_max
    other = Tx.objects.filter(owner=user, work_project=project).exclude(currency=currency).exclude(status=Status.CANCELED)
    pct = (spent * 100 / top).quantize(CENT, ROUND_HALF_UP) if top else None
    return {
        "currency": currency, "income": real["income_net"], "expense": spent, "committed": pend["expense"],
        "invested": real["contribution"] - real["withdrawal"],
        "available": None if top is None else top - spent,
        "pct": pct, "pct_bar": min(int(pct), 100) if pct is not None else 0,
        "reached": top is not None and spent > 0 and spent >= top,
        "exceeded": top is not None and spent > top,
        "has_entries": Tx.objects.filter(owner=user, work_project=project).exists(),
        "other_currency": other.count(),
    }


# ======================================================================
# Orçamentos
# ======================================================================
def budget_status(b):
    cats = category_ids(b.category) or None
    flt = {"projects": [b.project_id], "currency": b.currency, "category_ids_": cats, "epic_id": b.epic_id, "milestone_id": b.milestone_id,
           "work_project": b.work_project_id}
    owner = b.owner
    real = realized(owner, b.start_date, b.end_date, **flt)["expense_net"]
    pend_qs = open_transactions(owner, **flt).filter(due_date__gte=b.start_date, due_date__lte=b.end_date)
    committed = _agg(pend_qs, REMAINING)["expense"]
    pct = (real * 100 / b.amount).quantize(CENT, ROUND_HALF_UP)
    today = timezone.localdate()
    total_days = (b.end_date - b.start_date).days + 1
    if today < b.start_date:
        projection = real + committed
    elif today > b.end_date:
        projection = real
    else:
        elapsed = (today - b.start_date).days + 1
        projection = max((real * total_days / elapsed).quantize(CENT, ROUND_HALF_UP), real + committed)
    level = max([lv for lv in b.levels if pct >= lv], default=None)
    return {"budget": b, "amount": b.amount, "realized": real, "committed": committed, "available": b.amount - real,
            "available_projected": b.amount - real - committed, "pct": pct, "projection": projection,
            "deviation": projection - b.amount, "level": level, "exceeded": real > b.amount,
            "pct_bar": min(int(pct), 100)}


# ======================================================================
# Fluxo de caixa
# ======================================================================
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def add_months(d, n, day=None):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(day or d.day, calendar.monthrange(y, m)[1]))


def _bucket_start(d, gran):
    if gran == "week":
        return d - timedelta(days=d.weekday())
    if gran == "month":
        return d.replace(day=1)
    if gran == "year":
        return d.replace(month=1, day=1)
    return d


def _next_bucket(d, gran):
    return {"day": lambda: d + timedelta(days=1), "week": lambda: d + timedelta(days=7),
            "month": lambda: add_months(d, 1), "year": lambda: add_months(d, 12)}[gran]()


def _label(d, gran):
    if gran == "day":
        return f"{d:%d/%m}"
    if gran == "week":
        return f"sem {d:%d/%m}"
    if gran == "month":
        return f"{MONTHS[d.month - 1]}/{d:%y}"
    return str(d.year)


def _dir(kind, refund_kind):
    if kind in (Kind.INCOME, Kind.CONTRIBUTION):
        return 1
    if kind in (Kind.EXPENSE, Kind.WITHDRAWAL):
        return -1
    if kind == Kind.REFUND:
        return 1 if refund_kind == Kind.EXPENSE else -1
    return 0


def cash_flow(user, projects, gran, start, end, currency, work_project=None):
    """Série por período: saldo inicial, entradas/saídas realizadas e previstas, saldo final e projetado."""
    projects = list(projects)
    flt = {"projects": projects, "currency": currency, "work_project": work_project}
    opening = ZERO if work_project else project_opening(projects, currency)
    before = realized(user, None, start - timedelta(days=1), **flt)
    opening += before["inflow"] - before["outflow"]
    s_rows = settlements(user, **flt).filter(date__gte=start, date__lte=end).values_list(
        "date", "transaction__kind", "transaction__refund_of__kind", "amount")
    p_rows = open_transactions(user, **flt).filter(due_date__gte=start, due_date__lte=end).values_list(
        "due_date", "kind", "refund_of__kind", REMAINING)
    keys, k = [], _bucket_start(start, gran)
    while k <= end:
        keys.append(k)
        k = _next_bucket(k, gran)
    rows = {k: {"start": k, "label": _label(k, gran), "in_real": ZERO, "out_real": ZERO, "in_plan": ZERO, "out_plan": ZERO} for k in keys}
    for d_, kind, rk, amt in s_rows:
        sign = _dir(kind, rk)
        if sign:
            rows[_bucket_start(d_, gran)]["in_real" if sign > 0 else "out_real"] += amt
    for d_, kind, rk, amt in p_rows:
        sign = _dir(kind, rk)
        if sign:
            rows[_bucket_start(d_, gran)]["in_plan" if sign > 0 else "out_plan"] += amt
    out, bal, proj = [], opening, opening
    for k in keys:
        r = rows[k]
        r["opening"] = bal
        r["closing"] = bal + r["in_real"] - r["out_real"]
        proj = proj + r["in_real"] - r["out_real"] + r["in_plan"] - r["out_plan"]
        r["projected"] = proj
        bal = r["closing"]
        out.append(r)
    return {"rows": out, "opening": opening, "closing": out[-1]["closing"] if out else opening,
            "in_real": sum((r["in_real"] for r in out), ZERO), "out_real": sum((r["out_real"] for r in out), ZERO),
            "in_plan": sum((r["in_plan"] for r in out), ZERO), "out_plan": sum((r["out_plan"] for r in out), ZERO),
            "projected": out[-1]["projected"] if out else opening}


def monthly_series(user, projects, currency, months=6, today=None, work_project=None):
    today = today or timezone.localdate()
    first = add_months(today.replace(day=1), -(months - 1))
    cf = cash_flow(user, projects, "month", first, add_months(today.replace(day=1), 1) - timedelta(days=1), currency,
                   work_project)
    flt = {"projects": list(projects), "currency": currency, "work_project": work_project}
    inc, exp = {}, {}
    for d_, kind, rk, amt in settlements(user, **flt).filter(date__gte=first).values_list(
            "date", "transaction__kind", "transaction__refund_of__kind", "amount"):
        key = d_.replace(day=1)
        if kind == Kind.INCOME:
            inc[key] = inc.get(key, ZERO) + amt
        elif kind == Kind.REFUND and rk == Kind.INCOME:
            inc[key] = inc.get(key, ZERO) - amt
        elif kind == Kind.EXPENSE:
            exp[key] = exp.get(key, ZERO) + amt
        elif kind == Kind.REFUND and rk == Kind.EXPENSE:
            exp[key] = exp.get(key, ZERO) - amt
    return [{"label": r["label"], "income": inc.get(r["start"], ZERO), "expense": exp.get(r["start"], ZERO),
             "balance": r["closing"], "in_plan": r["in_plan"], "out_plan": r["out_plan"], "in_real": r["in_real"],
             "out_real": r["out_real"], "projected": r["projected"]} for r in cf["rows"]]


def by_category(user, projects, currency, kind, start, end, work_project=None):
    """Despesas ou receitas realizadas por categoria (líquidas de estornos)."""
    qs = settlements(user, projects=list(projects), currency=currency, work_project=work_project)
    if start:
        qs = qs.filter(date__gte=start)
    if end:
        qs = qs.filter(date__lte=end)
    rows = qs.filter(Q(transaction__kind=kind) | Q(transaction__kind="refund", transaction__refund_of__kind=kind)) \
        .values("transaction__category__name", "transaction__category__color") \
        .annotate(total=Sum(Case(When(transaction__kind="refund", then=-F("amount")), default=F("amount"), output_field=DEC)))
    out = [{"name": r["transaction__category__name"] or "Sem categoria", "color": r["transaction__category__color"] or "#94A3B8",
            "total": D(r["total"])} for r in rows if r["total"] and r["total"] > 0]
    return sorted(out, key=lambda x: -x["total"])


def cost_by_epic(user, project, work_project=None):
    """Custo (despesas líquidas realizadas) e comprometido por épico efetivo."""
    eff = Coalesce("transaction__task__epic_id", "transaction__epic_id")
    rows = settlements(user, projects=[project], work_project=work_project).annotate(eff=eff).filter(eff__isnull=False) \
        .filter(Q(transaction__kind="expense") | Q(transaction__kind="refund", transaction__refund_of__kind="expense")) \
        .values("eff").annotate(total=Sum(Case(When(transaction__kind="refund", then=-F("amount")), default=F("amount"), output_field=DEC)))
    cost = {r["eff"]: D(r["total"]) for r in rows}
    eff2 = Coalesce("task__epic_id", "epic_id")
    prows = open_transactions(user, projects=[project], work_project=work_project).filter(kind="expense").annotate(eff=eff2).filter(eff__isnull=False) \
        .values("eff").annotate(total=Sum(REMAINING))
    committed = {r["eff"]: D(r["total"]) for r in prows}
    from apps.epics.models import Epic
    epics = {e.pk: e for e in Epic.objects.filter(pk__in=set(cost) | set(committed))}
    return sorted(({"epic": epics[i], "cost": cost.get(i, ZERO), "committed": committed.get(i, ZERO)}
                   for i in epics), key=lambda x: -(x["cost"] + x["committed"]))


def epic_finance(user, epic):
    """Aba Financeiro do épico: orçamento, custos, receitas, saldo e movimentações (sem dupla contagem)."""
    flt = {"projects": [epic.project_id], "epic_id": epic.pk}
    real = realized(user, **flt)
    pend = pending(user, **flt)
    budget = FinancialBudget.objects.filter(owner=user, epic=epic, status="active").aggregate(s=Sum("amount"))["s"] or ZERO
    eff = Coalesce("task__epic_id", "epic_id")
    txs = list(Tx.objects.filter(owner=user, project=epic.project).annotate(eff=eff).filter(eff=epic.pk)
               .select_related("category", "task").order_by("-due_date", "-id"))
    return {"budget": budget, "cost": real["expense_net"], "pending_cost": pend["expense"], "income": real["income_net"],
            "pending_income": pend["income"], "balance": real["income_net"] - real["expense_net"],
            "available": budget - real["expense_net"] - pend["expense"] if budget else None, "transactions": txs,
            "attachments": [a for t in txs for a in t.attachments.all()] if txs else []}


# ======================================================================
# Recorrências e parcelamentos
# ======================================================================
STEP = {Frequency.MONTHLY: 1, Frequency.QUARTERLY: 3, Frequency.SEMIANNUAL: 6, Frequency.ANNUAL: 12}


def due_for(start, n, freq, interval_days=None, due_day=None):
    if freq == Frequency.WEEKLY:
        return start + timedelta(days=7 * n)
    if freq == Frequency.CUSTOM:
        return start + timedelta(days=(interval_days or 30) * n)
    first = start
    if due_day:
        first = add_months(start, 0, day=due_day)
        if first < start:
            first = add_months(first, 1, day=due_day)
    return add_months(first, STEP[freq] * n, day=due_day or start.day)


def ensure_occurrences(rec, today=None):
    """Gera ocorrências até 12 meses à frente. Idempotente (unicidade recorrência+sequência)."""
    today = today or timezone.localdate()
    if not rec.active:
        return 0
    horizon = today + timedelta(days=366)
    created, n = 0, 0
    while n < 500:
        if rec.occurrences is not None and n >= rec.occurrences:
            break
        due = due_for(rec.start_date, n, rec.frequency, rec.interval_days, rec.due_day)
        if (rec.end_date and due > rec.end_date) or due > horizon:
            break
        try:
            with transaction.atomic():
                _, was_new = Tx.objects.get_or_create(recurrence=rec, sequence=n, defaults={
                    "owner": rec.owner, "project": rec.project, "kind": rec.kind, "title": rec.title,
                    "planned_amount": rec.amount, "currency": rec.currency, "category": rec.category, "account": rec.account,
                    "work_project": rec.work_project, "counterparty": rec.counterparty, "competence_date": due, "due_date": due, "status": Status.PENDING})
        except IntegrityError:
            was_new = False
        created += was_new
        n += 1
    return created


def ensure_project_occurrences(project):
    return sum(ensure_occurrences(r) for r in project.finance_recurrences.filter(active=True))


@transaction.atomic
def cancel_future(rec, user, from_date=None):
    """Cancela ocorrências futuras sem liquidação e encerra a recorrência; o histórico realizado permanece."""
    from_date = from_date or timezone.localdate()
    rec = FinancialRecurrence.objects.select_for_update().get(pk=rec.pk, owner=user)
    n = 0
    for tx in rec.transactions.filter(due_date__gte=from_date).exclude(status=Status.CANCELED):
        if not tx.settlements.filter(reversed_at__isnull=True).exists():
            cancel_transaction(tx, user)
            n += 1
    rec.active = False
    rec.save(update_fields=["active", "updated_at"])
    log_activity(user, f"Recorrência encerrada: {rec.title} ({n} ocorrência(s) futura(s) cancelada(s))", rec.project)
    return n


def split_amount(total, count):
    """Divide em parcelas de 2 casas cuja soma é exatamente o total (resto na última)."""
    total = D(total)
    base = (total / count).quantize(CENT, rounding="ROUND_DOWN")
    parts = [base] * count
    parts[-1] = total - base * (count - 1)
    assert sum(parts, ZERO) == total
    return parts


@transaction.atomic
def create_installments(user, plan):
    """Cria as parcelas de um `FinancialInstallment` já salvo. Idempotente por (plano, sequência)."""
    parts = split_amount(plan.total_amount, plan.count)
    out = []
    for i, amount in enumerate(parts):
        due = due_for(plan.first_due, i, plan.frequency, plan.interval_days)
        tx, _ = Tx.objects.get_or_create(installment=plan, sequence=i, defaults={
            "owner": user, "project": plan.project, "work_project": plan.work_project, "kind": plan.kind, "title": f"{plan.title} ({i + 1}/{plan.count})",
            "planned_amount": amount, "currency": plan.currency, "competence_date": due, "due_date": due, "status": Status.PENDING})
        out.append(tx)
    log_activity(user, f"Parcelamento criado: {plan.title} em {plan.count}x", plan.project)
    return out


# ======================================================================
# Notificações (respeitam as preferências do usuário)
# ======================================================================
def preferences(user):
    from .models import FinancePreference
    return FinancePreference.objects.get_or_create(owner=user)[0]


def notifications(user, limit=8):
    from django.urls import reverse
    from apps.projects.models import Project
    if not Project.objects.filter(owner=user, finance_enabled=True).exists():
        return []
    pref = preferences(user)
    today = timezone.localdate()
    base = Tx.objects.filter(owner=user, project__finance_enabled=True).exclude(status=Status.CANCELED) \
        .filter(settled_amount__lt=F("planned_amount")).exclude(kind=Kind.TRANSFER).select_related("project", "recurrence")
    out = []
    if pref.notify_overdue:
        for t in base.filter(due_date__lt=today).order_by("due_date")[:limit]:
            out.append({"icon": "alert-triangle", "tone": "danger", "url": t.get_absolute_url(),
                        "text": f"{'A receber' if t.direction > 0 else 'A pagar'} atrasado: {t.title}", "sub": f"{t.project.name} · venceu {t.due_date:%d/%m}"})
    soon = base.filter(due_date__gte=today, due_date__lte=today + timedelta(days=pref.notify_days)).order_by("due_date")
    for t in soon[:limit]:
        sub = t.recurrence_id and t.recurrence.is_subscription
        if sub and pref.notify_subscriptions:
            out.append({"icon": "repeat", "tone": "info", "url": t.get_absolute_url(), "text": f"Renovação de assinatura: {t.title}",
                        "sub": f"{t.project.name} · {t.due_date:%d/%m}"})
        elif pref.notify_due:
            out.append({"icon": "calendar-due", "tone": "warning", "url": t.get_absolute_url(),
                        "text": f"{'Recebimento' if t.direction > 0 else 'Vencimento'} próximo: {t.title}",
                        "sub": f"{t.project.name} · {t.due_date:%d/%m}"})
    if pref.notify_budget:
        for b in FinancialBudget.objects.filter(owner=user, status="active", project__finance_enabled=True,
                                                start_date__lte=today, end_date__gte=today).select_related("project", "category", "epic"):
            s = budget_status(b)
            if s["exceeded"] or s["level"]:
                out.append({"icon": "chart-pie", "tone": "danger" if s["exceeded"] else "warning",
                            "url": reverse("finance:budgets", args=[b.project_id]),
                            "text": f"Orçamento {'excedido' if s['exceeded'] else 'em ' + str(s['level']) + '%'}: {b.name}",
                            "sub": f"{b.project.name} · {s['pct']}% utilizado"})
    return out[:limit * 2]
