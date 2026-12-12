import json
from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.epics.models import Epic
from apps.projects.models import Project
from apps.workprojects.context import current_project

from . import backup, exports, importer, reports, selectors
from . import services as svc
from .forms import (AccountForm, AttachmentForm, BudgetForm, CategoryForm, InstallmentForm, PreferenceForm, ProjectFinanceForm,
                    RecurrenceForm, RefundForm, SettleForm, TransactionForm)
from .models import (FinancialAccount, FinancialAttachment, FinancialBudget, FinancialCategory, FinancialRecurrence,
                     FinancialSettlement, FinancialTransaction as Tx, Kind, Status)

TABS = [("dashboard", "Visão financeira"), ("tx_list", "Movimentações"), ("incomes", "Receitas"), ("expenses", "Despesas"),
        ("payables", "Contas a pagar"), ("receivables", "Contas a receber"), ("cashflow", "Fluxo de caixa"),
        ("budgets", "Orçamentos"), ("categories", "Categorias"), ("reports", "Relatórios"), ("settings", "Configurações")]


# ---------- helpers ----------
def _project(request, pk):
    """Projeto do usuário com o módulo habilitado; senão 404 (os dados continuam preservados)."""
    p = get_object_or_404(Project.objects.select_related("type"), pk=pk, owner=request.user)
    if not p.finance_enabled:
        raise Http404("Módulo financeiro desabilitado neste projeto.")
    svc.ensure_categories(p)
    svc.ensure_project_occurrences(p)
    return p


def _tx(request, project, pk):
    return get_object_or_404(Tx.objects.select_related("category", "account", "to_account", "epic", "task", "milestone", "refund_of", "project"),
                             pk=pk, project=project, owner=request.user)


def _in_context(wp, qs):
    """Restringe ao projeto selecionado no cabeçalho (sem seleção, o workspace inteiro)."""
    return qs.filter(work_project=wp) if wp else qs


def _initial(request, project, obj=None):
    """Registro novo nasce no projeto em contexto."""
    return None if obj else {"work_project": current_project(request, project)}


def _ctx(project, tab, **extra):
    return {"project": project, "tabs": [(k, label, reverse(f"finance:{k}", args=[project.pk])) for k, label in TABS], "tab": tab, "cur": project.finance_currency,
            "breadcrumbs": [("Projetos", reverse("projects:list")), (project.name, project.get_absolute_url()), ("Financeiro", None)], **extra}


def _msg(request, exc):
    if isinstance(exc, ValidationError):
        text = " ".join(exc.messages)
    else:
        text = str(exc)
    messages.error(request, text)


def _back(request, fallback):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else fallback)


def _hx_refresh(request, fallback):
    if request.headers.get("HX-Request"):
        r = HttpResponse(status=204)
        r["HX-Refresh"] = "true"
        return r
    return _back(request, fallback)


def _json_default(o):
    return float(o) if hasattr(o, "quantize") else str(o)


# ---------- dashboard ----------
def dashboard(request, project_pk):
    p = _project(request, project_pk)
    u, g = request.user, request.GET
    start, end = svc.period_bounds(g.get("periodo", "mes"))
    if g.get("de") or g.get("ate"):
        from django.utils.dateparse import parse_date
        start, end = parse_date(g.get("de") or "") or start, parse_date(g.get("ate") or "") or end
    cat = p.finance_categories.filter(pk=g["categoria"]).first() if g.get("categoria", "").isdigit() else None
    epic_id = int(g["epico"]) if g.get("epico", "").isdigit() else None
    cur = p.finance_currency
    wp = current_project(request, p)
    ind = svc.indicators(u, [p], start, end, cur, cat, epic_id, work_project=wp)
    today = timezone.localdate()
    series = svc.monthly_series(u, [p], cur, 6, work_project=wp)
    budgets = [svc.budget_status(b) for b in _in_context(wp, FinancialBudget.objects.filter(owner=u, project=p, status="active", end_date__gte=today))
               .select_related("category", "epic")]
    exp_cat = svc.by_category(u, [p], cur, "expense", start, end, wp)
    inc_cat = svc.by_category(u, [p], cur, "income", start, end, wp)
    recent_qs = selectors.base(u, p, wp).exclude(status=Status.CANCELED)
    if g.get("status") == "atrasado":
        recent_qs = recent_qs.filter(due_date__lt=today).exclude(status=Status.SETTLED)
    elif g.get("status") in Status.values:
        recent_qs = recent_qs.filter(status=g["status"])
    if g.get("tipo") in Kind.values:
        recent_qs = recent_qs.filter(kind=g["tipo"])
    charts = {"months": [r["label"] for r in series], "income": [r["income"] for r in series], "expense": [r["expense"] for r in series],
              "balance": [r["balance"] for r in series], "projected": [r["projected"] for r in series],
              "in_real": [r["in_real"] for r in series], "out_real": [r["out_real"] for r in series],
              "in_plan": [r["in_plan"] for r in series], "out_plan": [r["out_plan"] for r in series],
              "exp_cat": exp_cat, "inc_cat": inc_cat,
              "budget": [{"name": b["budget"].name, "amount": b["amount"], "realized": b["realized"], "committed": b["committed"]} for b in budgets[:8]]}
    ctx = _ctx(p, "dashboard", budget_project=wp, budget_panel=svc.project_finance(u, wp) if wp else None, ind=ind, start=start, end=end, budgets=budgets, alerts=[b for b in budgets if b["level"] or b["exceeded"]],
               recent=recent_qs.order_by("-updated_at")[:6], upcoming=selectors.upcoming(u, p, work_project=wp), overdue=selectors.overdue(u, p, work_project=wp),
               recurring=[r for r in selectors.recurring(u, p, wp) if r.active][:5], epic_costs=svc.cost_by_epic(u, p, wp)[:6],
               charts=json.dumps(charts, default=_json_default), categories=p.finance_categories.filter(active=True),
               epics=_in_context(wp, Epic.objects.filter(project=p, owner=u, archived=False)), statuses=Status.choices, kinds=Kind.choices,
               periods=[("mes", "Este mês"), ("mes_anterior", "Mês anterior"), ("trimestre", "Trimestre"), ("ano", "Ano"), ("30d", "30 dias"), ("tudo", "Tudo")],
               sel_period=g.get("periodo", "mes"))
    return render(request, "finance/dashboard.html", ctx)


# ---------- movimentações ----------
def tx_list(request, project_pk, group="all"):
    p = _project(request, project_pk)
    kinds = {"incomes": [Kind.INCOME], "expenses": [Kind.EXPENSE]}.get(group)
    tab = {"incomes": "incomes", "expenses": "expenses"}.get(group, "tx_list")
    wp = current_project(request, p)
    qs = selectors.filtered(request.user, p, request.GET, kinds, wp)
    items = list(qs[:300])
    return render(request, "finance/tx_list.html", _ctx(
        p, tab, items=items, group=group, kinds=Kind.choices, statuses=Status.choices + [("atrasado", "Atrasado")],
        categories=p.finance_categories.filter(active=True), epics=_in_context(wp, Epic.objects.filter(project=p, owner=request.user, archived=False)),
        periods=[("mes", "Este mês"), ("mes_anterior", "Mês anterior"), ("trimestre", "Trimestre"), ("ano", "Ano"), ("30d", "30 dias"), ("tudo", "Tudo")],
        sel_period=request.GET.get("periodo", "mes"), total=sum((t.planned_amount for t in items if not t.is_canceled), svc.ZERO),
        new_kind=(kinds or [""])[0]))


def tx_form(request, project_pk, pk=None):
    p = _project(request, project_pk)
    obj = _tx(request, p, pk) if pk else None
    form = TransactionForm(request.POST or None, instance=obj, user=request.user, project=p, kind=request.GET.get("tipo") or None,
                           initial=_initial(request, p, obj))
    if request.method == "POST" and form.is_valid():
        try:
            tx = form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, "Movimentação salva.")
            if request.headers.get("HX-Request"):
                return _hx_refresh(request, tx.get_absolute_url())
            return redirect(tx.get_absolute_url() if pk else reverse("finance:tx_list", args=[p.pk]))
    ctx = _ctx(p, "tx_list", form=form, obj=obj, title="Editar movimentação" if obj else "Nova movimentação")
    return render(request, "finance/_tx_form_modal.html" if request.headers.get("HX-Request") else "finance/tx_form.html", ctx)


def tx_detail(request, project_pk, pk):
    p = _project(request, project_pk)
    tx = _tx(request, p, pk)
    ctx = _ctx(p, "tx_list", tx=tx, settlements=tx.settlements.select_related("account"), attachments=tx.attachments.all(),
               changes=tx.changes.all()[:30], refunds=tx.refunds.all(),
               settle_form=SettleForm(user=request.user, project=p, tx=tx), refund_form=RefundForm(), attach_form=AttachmentForm())
    return render(request, "finance/tx_detail.html", ctx)


@require_POST
def tx_duplicate(request, project_pk, pk):
    p = _project(request, project_pk)
    copy = svc.duplicate_transaction(_tx(request, p, pk), request.user)
    messages.success(request, "Movimentação duplicada.")
    return redirect(reverse("finance:tx_edit", args=[p.pk, copy.pk]))


@require_POST
def tx_cancel(request, project_pk, pk):
    p = _project(request, project_pk)
    try:
        svc.cancel_transaction(_tx(request, p, pk), request.user)
        messages.success(request, "Movimentação cancelada.")
    except ValidationError as exc:
        _msg(request, exc)
    return _back(request, reverse("finance:tx_detail", args=[p.pk, pk]))


@require_POST
def tx_settle(request, project_pk, pk):
    p = _project(request, project_pk)
    tx = _tx(request, p, pk)
    form = SettleForm(request.POST, user=request.user, project=p, tx=tx)
    if form.is_valid():
        d = form.cleaned_data
        try:
            svc.settle(tx, request.user, d["amount"], d["date"], d["account"], d["payment_method"], d["notes"])
            messages.success(request, "Pagamento registrado." if tx.direction < 0 else "Recebimento registrado.")
        except ValidationError as exc:
            _msg(request, exc)
    else:
        messages.error(request, "; ".join(f"{f}: {' '.join(e)}" for f, e in form.errors.items()))
    return _back(request, reverse("finance:tx_detail", args=[p.pk, pk]))


@require_POST
def settlement_reverse(request, project_pk, pk, sid):
    p = _project(request, project_pk)
    s = get_object_or_404(FinancialSettlement, pk=sid, transaction__project=p, transaction_id=pk, owner=request.user)
    try:
        svc.reverse_settlement(s, request.user)
        messages.success(request, "Liquidação revertida.")
    except ValidationError as exc:
        _msg(request, exc)
    return redirect(reverse("finance:tx_detail", args=[p.pk, pk]))


@require_POST
def tx_refund(request, project_pk, pk):
    p = _project(request, project_pk)
    form = RefundForm(request.POST)
    if form.is_valid():
        try:
            svc.create_refund(_tx(request, p, pk), request.user, form.cleaned_data["amount"], form.cleaned_data["date"])
            messages.success(request, "Estorno registrado.")
        except ValidationError as exc:
            _msg(request, exc)
    else:
        messages.error(request, "Informe valor e data do estorno.")
    return redirect(reverse("finance:tx_detail", args=[p.pk, pk]))


@require_POST
def attachment_add(request, project_pk, pk):
    p = _project(request, project_pk)
    tx = _tx(request, p, pk)
    form = AttachmentForm(request.POST, request.FILES)
    if form.is_valid():
        f = form.cleaned_data["file"]
        FinancialAttachment.objects.create(owner=request.user, transaction=tx, file=f, name=f.name[:160], size=f.size,
                                           content_type=(f.content_type or "")[:80])
        messages.success(request, "Comprovante anexado.")
    else:
        messages.error(request, " ".join(form.errors.get("file", ["Arquivo inválido."])))
    return redirect(reverse("finance:tx_detail", args=[p.pk, pk]))


def attachment_download(request, project_pk, pk, aid):
    """Anexos são privados: só o dono, via esta view (nunca por URL pública)."""
    p = _project(request, project_pk)
    a = get_object_or_404(FinancialAttachment, pk=aid, transaction_id=pk, transaction__project=p, owner=request.user)
    try:
        resp = FileResponse(a.file.open("rb"), as_attachment=True, filename=a.name)
    except FileNotFoundError:
        raise Http404("Arquivo indisponível.")
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Cache-Control"] = "private, no-store"
    return resp


@require_POST
def attachment_delete(request, project_pk, pk, aid):
    p = _project(request, project_pk)
    a = get_object_or_404(FinancialAttachment, pk=aid, transaction_id=pk, transaction__project=p, owner=request.user)
    a.file.delete(save=False)
    a.delete()
    messages.success(request, "Anexo removido.")
    return redirect(reverse("finance:tx_detail", args=[p.pk, pk]))


# ---------- contas a pagar / receber ----------
def obligations(request, project_pk, inflow):
    p = _project(request, project_pk)
    flt = request.GET.get("filtro", "abertas")
    items = list(selectors.obligations(request.user, p, inflow, flt, current_project(request, p))[:300])
    ctx = _ctx(p, "receivables" if inflow else "payables", items=items, inflow=inflow, flt=flt, filters=selectors.OBLIGATION_FILTERS,
               title="Contas a receber" if inflow else "Contas a pagar", accounts=selectors.accounts_for(request.user, p),
               today=timezone.localdate(), total_remaining=sum((t.remaining for t in items), svc.ZERO),
               new_kind=Kind.INCOME if inflow else Kind.EXPENSE)
    return render(request, "finance/obligations.html", ctx)


# ---------- fluxo de caixa ----------
def cashflow(request, project_pk):
    p = _project(request, project_pk)
    gran = request.GET.get("granularidade", "month")
    gran = gran if gran in ("day", "week", "month", "year") else "month"
    today = timezone.localdate()
    default = {"day": (today - timedelta(days=14), today + timedelta(days=15)),
               "week": (today - timedelta(weeks=4), today + timedelta(weeks=8)),
               "month": (svc.add_months(today.replace(day=1), -3), svc.add_months(today.replace(day=1), 9) - timedelta(days=1)),
               "year": (today.replace(month=1, day=1).replace(year=today.year - 1), today.replace(month=12, day=31).replace(year=today.year + 1))}[gran]
    from django.utils.dateparse import parse_date
    start = parse_date(request.GET.get("de") or "") or default[0]
    end = parse_date(request.GET.get("ate") or "") or default[1]
    if end < start or (end - start).days > 1100:
        messages.error(request, "Período inválido (máximo de ~3 anos).")
        start, end = default
    cf = svc.cash_flow(request.user, [p], gran, start, end, p.finance_currency, current_project(request, p))
    chart = {"labels": [r["label"] for r in cf["rows"]], "closing": [r["closing"] for r in cf["rows"]], "projected": [r["projected"] for r in cf["rows"]],
             "in_real": [r["in_real"] for r in cf["rows"]], "out_real": [r["out_real"] for r in cf["rows"]],
             "in_plan": [r["in_plan"] for r in cf["rows"]], "out_plan": [r["out_plan"] for r in cf["rows"]]}
    return render(request, "finance/cashflow.html", _ctx(
        p, "cashflow", cf=cf, gran=gran, start=start, end=end, chart=json.dumps(chart, default=_json_default), today=today,
        grans=[("day", "Diário"), ("week", "Semanal"), ("month", "Mensal"), ("year", "Anual")]))


# ---------- orçamentos ----------
def budgets(request, project_pk):
    p = _project(request, project_pk)
    qs = _in_context(current_project(request, p), FinancialBudget.objects.filter(owner=request.user, project=p)) \
        .select_related("category", "epic", "milestone")
    show_all = request.GET.get("arquivados") == "1"
    items = [svc.budget_status(b) for b in (qs if show_all else qs.filter(status="active"))]
    return render(request, "finance/budgets.html", _ctx(p, "budgets", items=items, show_all=show_all))


def budget_form(request, project_pk, pk=None):
    p = _project(request, project_pk)
    obj = get_object_or_404(FinancialBudget, pk=pk, project=p, owner=request.user) if pk else None
    form = BudgetForm(request.POST or None, instance=obj, user=request.user, project=p, initial=_initial(request, p, obj))
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Orçamento salvo.")
        return redirect(reverse("finance:budgets", args=[p.pk]))
    return render(request, "finance/form.html", _ctx(p, "budgets", form=form, title="Editar orçamento" if obj else "Novo orçamento",
                                                     cancel=reverse("finance:budgets", args=[p.pk])))


@require_POST
def budget_archive(request, project_pk, pk):
    p = _project(request, project_pk)
    b = get_object_or_404(FinancialBudget, pk=pk, project=p, owner=request.user)
    b.status = "active" if b.status == "archived" else "archived"
    b.save(update_fields=["status", "updated_at"])
    return redirect(reverse("finance:budgets", args=[p.pk]))


# ---------- categorias ----------
def categories(request, project_pk):
    p = _project(request, project_pk)
    cats = FinancialCategory.objects.filter(project=p, owner=request.user).select_related("parent").order_by("parent_id", "name")
    return render(request, "finance/categories.html", _ctx(p, "categories", items=cats))


def category_form(request, project_pk, pk=None):
    p = _project(request, project_pk)
    obj = get_object_or_404(FinancialCategory, pk=pk, project=p, owner=request.user) if pk else None
    form = CategoryForm(request.POST or None, instance=obj, user=request.user, project=p)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, "Categoria salva.")
            return redirect(reverse("finance:categories", args=[p.pk]))
    return render(request, "finance/form.html", _ctx(p, "categories", form=form, title="Editar categoria" if obj else "Nova categoria",
                                                     cancel=reverse("finance:categories", args=[p.pk])))


@require_POST
def category_toggle(request, project_pk, pk):
    p = _project(request, project_pk)
    c = get_object_or_404(FinancialCategory, pk=pk, project=p, owner=request.user)
    c.active = not c.active
    c.save(update_fields=["active", "updated_at"])
    return redirect(reverse("finance:categories", args=[p.pk]))


# ---------- contas, recorrências, parcelamentos ----------
def accounts(request, project_pk):
    p = _project(request, project_pk)
    items = FinancialAccount.objects.filter(owner=request.user).prefetch_related("projects")
    wp = current_project(request, p)
    rows = []
    for a in items:
        real = a.opening_balance + sum((s.amount * (1 if (s.transaction.direction > 0) else -1) for s in a.settlements.filter(reversed_at__isnull=True)
                                        .select_related("transaction", "transaction__refund_of") if s.transaction.direction), svc.ZERO)
        out = sum((t.planned_amount for t in a.transactions.filter(kind=Kind.TRANSFER).exclude(status=Status.CANCELED)), svc.ZERO)
        inc = sum((t.planned_amount for t in a.incoming_transfers.exclude(status=Status.CANCELED)), svc.ZERO)
        project_share = sum((s.amount * s.transaction.direction for s in a.settlements.filter(reversed_at__isnull=True, transaction__project=p,
                                                                      **({"transaction__work_project": wp} if wp else {}))
                             .select_related("transaction", "transaction__refund_of")), svc.ZERO)
        rows.append({"a": a, "real": real - out + inc, "project_share": project_share})
    return render(request, "finance/accounts.html", _ctx(p, "settings", rows=rows))


def account_form(request, project_pk, pk=None):
    p = _project(request, project_pk)
    obj = get_object_or_404(FinancialAccount, pk=pk, owner=request.user) if pk else None
    form = AccountForm(request.POST or None, instance=obj, user=request.user)
    if request.method == "POST" and form.is_valid():
        a = form.save()
        if not pk and not a.projects.exists():
            pass
        messages.success(request, "Conta salva.")
        return redirect(reverse("finance:accounts", args=[p.pk]))
    return render(request, "finance/form.html", _ctx(p, "settings", form=form, title="Editar conta" if obj else "Nova conta",
                                                     cancel=reverse("finance:accounts", args=[p.pk])))


def recurrences(request, project_pk):
    p = _project(request, project_pk)
    wp = current_project(request, p)
    return render(request, "finance/recurrences.html", _ctx(p, "settings", items=selectors.recurring(request.user, p, wp),
                                                            plans=_in_context(wp, p.finance_installments.filter(owner=request.user))))


def recurrence_form(request, project_pk):
    p = _project(request, project_pk)
    form = RecurrenceForm(request.POST or None, user=request.user, project=p, initial=_initial(request, p))
    if request.method == "POST" and form.is_valid():
        rec = form.save()
        n = svc.ensure_occurrences(rec)
        messages.success(request, f"Recorrência criada com {n} ocorrência(s).")
        return redirect(reverse("finance:recurrences", args=[p.pk]))
    return render(request, "finance/form.html", _ctx(p, "settings", form=form, title="Nova movimentação recorrente",
                                                     cancel=reverse("finance:recurrences", args=[p.pk])))


@require_POST
def recurrence_cancel(request, project_pk, pk):
    p = _project(request, project_pk)
    rec = get_object_or_404(FinancialRecurrence, pk=pk, project=p, owner=request.user)
    n = svc.cancel_future(rec, request.user)
    messages.success(request, f"Recorrência encerrada; {n} ocorrência(s) futura(s) cancelada(s). O histórico realizado foi mantido.")
    return redirect(reverse("finance:recurrences", args=[p.pk]))


def installment_form(request, project_pk):
    p = _project(request, project_pk)
    form = InstallmentForm(request.POST or None, user=request.user, project=p, initial=_initial(request, p))
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        svc.create_installments(request.user, plan)
        messages.success(request, f"{plan.count} parcelas criadas (soma = {plan.total_amount}).")
        return redirect(reverse("finance:tx_list", args=[p.pk]))
    return render(request, "finance/form.html", _ctx(p, "tx_list", form=form, title="Nova despesa parcelada",
                                                     cancel=reverse("finance:tx_list", args=[p.pk])))


# ---------- relatórios ----------
def reports_view(request, project_pk):
    p = _project(request, project_pk)
    g = request.GET
    kind = g.get("relatorio", "receitas_despesas")
    if kind not in dict(reports.REPORTS):
        kind = "receitas_despesas"
    d_start, d_end = reports.default_range()
    from django.utils.dateparse import parse_date
    start, end = parse_date(g.get("de") or "") or d_start, parse_date(g.get("ate") or "") or d_end
    scope = g.get("escopo", "projeto")
    projects = list(Project.objects.filter(owner=request.user, finance_enabled=True).select_related("type")) if scope == "todos" else [p]
    wp = current_project(request, p) if scope != "todos" else None
    rep = reports.build(request.user, kind, projects, start, end, p.finance_currency, wp)
    fmt = g.get("formato")
    if fmt in exports.FORMATS:
        fn, ctype = exports.FORMATS[fmt]
        resp = HttpResponse(fn(rep), content_type=ctype)
        resp["Content-Disposition"] = f'attachment; filename="financeiro-{kind}.{fmt}"'
        return resp
    return render(request, "finance/reports.html", _ctx(p, "reports", rep=rep, kind=kind, reports=reports.REPORTS, start=start, end=end, scope=scope))


# ---------- importação ----------
def import_view(request, project_pk):
    p = _project(request, project_pk)
    sess_key = f"fin_import_{p.pk}"
    ctx = _ctx(p, "tx_list", fields=importer.FIELDS, step="upload")
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "upload":
            f = request.FILES.get("file")
            try:
                if not f:
                    raise ValidationError("Selecione um arquivo.")
                text = importer.decode(f.read())
                headers, rows = importer.parse_ofx(text) if f.name.lower().endswith(".ofx") else importer.parse_csv(text)
                request.session[sess_key] = {"headers": headers, "rows": rows}
                ctx.update(step="map", headers=list(enumerate(headers)), mapping=importer.guess_mapping(headers), sample=rows[:3])
            except ValidationError as exc:
                _msg(request, exc)
        elif action in ("preview", "confirm"):
            data = request.session.get(sess_key)
            if not data:
                messages.error(request, "Sessão de importação expirada. Envie o arquivo novamente.")
                return redirect(reverse("finance:import", args=[p.pk]))
            mapping = {f: int(request.POST[f"map_{f}"]) for f, _, _ in importer.FIELDS if request.POST.get(f"map_{f}", "").isdigit()}
            missing = [label for f, label, req in importer.FIELDS if req and f not in mapping]
            if missing:
                messages.error(request, "Mapeie as colunas obrigatórias: " + ", ".join(missing))
                ctx.update(step="map", headers=list(enumerate(data["headers"])), mapping=mapping, sample=data["rows"][:3])
            else:
                default_kind = request.POST.get("default_kind", "expense")
                items = importer.preview(request.user, p, data["headers"], data["rows"], mapping, default_kind)
                if action == "confirm":
                    created, skipped = importer.commit(request.user, p, items, request.POST.get("include_duplicates") == "1",
                                                       current_project(request, p))
                    request.session.pop(sess_key, None)
                    errors = [i for i in items if i["errors"]]
                    ctx.update(step="done", created=created, skipped=skipped, errors=errors)
                else:
                    ctx.update(step="preview", items=items, mapping=mapping, default_kind=default_kind,
                               ok=sum(1 for i in items if not i["fatal"] and not i["duplicate"]),
                               dups=sum(1 for i in items if i["duplicate"]), bad=sum(1 for i in items if i["fatal"]))
    return render(request, "finance/import.html", ctx)


# ---------- configurações / backup ----------
def settings_view(request, project_pk):
    p = _project(request, project_pk)
    pref = svc.preferences(request.user)
    form = ProjectFinanceForm(request.POST or None, instance=p, prefix="p")
    pform = PreferenceForm(request.POST or None, instance=pref, prefix="n")
    if request.method == "POST" and form.is_valid() and pform.is_valid():
        form.save()
        pform.save()
        messages.success(request, "Configurações salvas.")
        return redirect(reverse("finance:settings", args=[p.pk]))
    return render(request, "finance/settings.html", _ctx(p, "settings", form=form, pform=pform))


def backup_download(request, project_pk):
    p = _project(request, project_pk)
    payload = json.dumps(backup.export_project(request.user, p), ensure_ascii=False)
    resp = HttpResponse(payload, content_type="application/json; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="financeiro-projeto-{p.pk}.json"'
    return resp


@require_POST
def backup_restore(request, project_pk):
    p = _project(request, project_pk)
    f = request.FILES.get("file")
    try:
        if not f or f.size > 50 * 1024 * 1024:
            raise ValidationError("Envie um arquivo JSON de backup (até 50 MB).")
        try:
            data = json.loads(f.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError("JSON inválido.") from exc
        res = backup.restore_project(request.user, p, data)
        messages.success(request, f"Restauração concluída: {res['created']} movimentação(ões) nova(s), {res['skipped']} já existente(s).")
    except ValidationError as exc:
        _msg(request, exc)
    return redirect(reverse("finance:settings", args=[p.pk]))


# ---------- Home global ----------
@require_POST
def toggle_hide(request):
    pref = svc.preferences(request.user)
    pref.hide_values = not pref.hide_values
    pref.save(update_fields=["hide_values", "updated_at"])
    return redirect(request.POST.get("next") if (request.POST.get("next") or "").startswith("/") else "dashboard:home")
