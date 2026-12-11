import json
import tempfile
from datetime import date, timedelta
from decimal import Decimal as Dc

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.epics import services as epic_svc
from apps.epics.models import Epic, Milestone
from apps.projects.models import Project, ProjectType
from apps.tasks.models import Task

from . import backup, exports, importer, reports, services as svc
from .models import (FinancialAccount, FinancialBudget, FinancialCategory, FinancialInstallment, FinancialRecurrence,
                     FinancialSettlement, FinancialTransaction as Tx, Kind, Status)
from .templatetags.finance_tags import brl

User = get_user_model()
TMP = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP)
class Base(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a", "a@x.com", "Senha-forte-123")
        self.b = User.objects.create_user("b", "b@x.com", "Senha-forte-123")
        self.client.force_login(self.a)
        self.today = timezone.localdate()
        self.p = Project.objects.create(owner=self.a, name="Loja", type=ProjectType.objects.get(owner=self.a, name="Empreendedorismo"), finance_enabled=True)
        self.p2 = Project.objects.create(owner=self.a, name="Viagem", type=ProjectType.objects.get(owner=self.a, name="Viagens e eventos"), finance_enabled=True)
        svc.ensure_categories(self.p)
        svc.ensure_categories(self.p2)

    def tx(self, kind=Kind.EXPENSE, amount="100", due=None, project=None, **kw):
        project = project or self.p
        t = Tx(owner=self.a, project=project, kind=kind, title=kw.pop("title", "Mov"), planned_amount=Dc(amount), currency=kw.pop("currency", "BRL"),
               competence_date=due or self.today, due_date=due or self.today, status=kw.pop("status", Status.PENDING), **kw)
        return svc.save_transaction(t, self.a)

    def pay(self, tx, amount=None, day=None, **kw):
        return svc.settle(tx, self.a, amount if amount is not None else tx.remaining, day or self.today, **kw)

    def ind(self, **kw):
        s, e = svc.period_bounds("mes")
        return svc.indicators(self.a, [self.p], kw.get("start", s), kw.get("end", e), "BRL")

    def url(self, name, *a, p=None):
        return reverse(f"finance:{name}", args=[(p or self.p).pk, *a])


class MoneyTests(Base):
    def test_decimal_parsing_and_no_float(self):
        self.assertEqual(svc.D("R$ 1.234,56"), Dc("1234.56"))
        self.assertEqual(svc.D("10,5"), Dc("10.50"))
        self.assertEqual(svc.D("1234.5"), Dc("1234.50"))
        with self.assertRaises(TypeError):
            svc.D(1.1)
        with self.assertRaises(ValidationError):
            svc.D("abc")

    def test_brl_format(self):
        self.assertEqual(brl(Dc("1234.5")), "R$ 1.234,50")
        self.assertEqual(brl(Dc("-9.9")), "-R$ 9,90")
        self.assertEqual(brl(Dc("5"), "USD"), "US$ 5,00")
        self.assertEqual(brl(None), "—")

    def test_split_installments_sum_exact(self):
        for total, n in (("100.00", 3), ("0.10", 3), ("1000.01", 7), ("99.99", 12)):
            parts = svc.split_amount(total, n)
            self.assertEqual(sum(parts), Dc(total))
            self.assertEqual(len(parts), n)
            self.assertTrue(all(x > 0 for x in parts))


class ModelRuleTests(Base):
    def test_db_constraints(self):
        t = self.tx()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tx.objects.filter(pk=t.pk).update(settled_amount=Dc("999"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tx.objects.filter(pk=t.pk).update(planned_amount=0)
        a = FinancialAccount.objects.create(owner=self.a, name="C1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tx.objects.filter(pk=t.pk).update(account=a, to_account=a)

    def test_cross_project_links_rejected(self):
        e2 = Epic.objects.create(owner=self.a, project=self.p2, name="X", status=epic_svc.default_status(self.p2))
        with self.assertRaises(ValidationError):
            self.tx(epic=e2)
        cat2 = self.p2.finance_categories.first()
        with self.assertRaises(ValidationError):
            self.tx(category=cat2)

    def test_foreign_account_rejected(self):
        alien = FinancialAccount.objects.create(owner=self.b, name="Alheia")
        with self.assertRaises(ValidationError):
            self.tx(account=alien)

    def test_refund_requires_original_and_transfer_requires_accounts(self):
        with self.assertRaises(ValidationError):
            self.tx(Kind.REFUND)
        with self.assertRaises(ValidationError):
            self.tx(Kind.TRANSFER)

    def test_default_categories_by_type(self):
        self.assertTrue(self.p.finance_categories.filter(name="Prestação de serviços", kind="income").exists())
        self.assertTrue(self.p2.finance_categories.filter(name="Hospedagem").exists())
        self.assertFalse(self.p2.finance_categories.filter(name="Prestação de serviços").exists())
        n = self.p.finance_categories.count()
        svc.ensure_categories(self.p)
        self.assertEqual(self.p.finance_categories.count(), n)


class SettlementTests(Base):
    def test_partial_then_full_without_duplicating(self):
        t = self.tx(amount="100")
        self.pay(t, "30")
        t.refresh_from_db()
        self.assertEqual((t.status, t.settled_amount, t.remaining), (Status.PARTIAL, Dc("30"), Dc("70")))
        self.pay(t, "70")
        t.refresh_from_db()
        self.assertEqual((t.status, t.settled_amount), (Status.SETTLED, Dc("100")))
        self.assertEqual(Tx.objects.count(), 1)
        self.assertEqual(t.settlements.count(), 2)
        self.assertEqual(t.display_status[0], "Pago")

    def test_received_label_for_income(self):
        t = self.tx(Kind.INCOME, "50")
        self.pay(t)
        t.refresh_from_db()
        self.assertEqual(t.display_status[0], "Recebido")

    def test_overpayment_future_canceled_rejected(self):
        t = self.tx(amount="100")
        for amount, day in (("100.01", None), ("10", self.today + timedelta(days=1))):
            with self.assertRaises(ValidationError):
                svc.settle(t, self.a, amount, day)
        svc.cancel_transaction(t, self.a)
        with self.assertRaises(ValidationError):
            self.pay(Tx.objects.get(pk=t.pk), "10")

    def test_overdue_computed_not_stored(self):
        t = self.tx(due=self.today - timedelta(days=3))
        self.assertTrue(t.is_overdue)
        self.assertEqual(t.display_status[0], "Atrasado")
        self.assertEqual(t.status, Status.PENDING)
        self.pay(t)
        t.refresh_from_db()
        self.assertFalse(t.is_overdue)
        future = self.tx(due=self.today + timedelta(days=1))
        self.assertFalse(future.is_overdue)

    def test_reverse_settlement_restores_status(self):
        t = self.tx(amount="100")
        s = self.pay(t, "100")
        svc.reverse_settlement(s, self.a)
        t.refresh_from_db()
        self.assertEqual((t.status, t.settled_amount), (Status.PENDING, Dc("0")))
        with self.assertRaises(ValidationError):
            svc.reverse_settlement(s, self.a)
        self.assertEqual(t.changes.filter(field="liquidação revertida").count(), 1)

    def test_cannot_cancel_with_settlement_must_refund(self):
        t = self.tx(amount="100")
        self.pay(t, "40")
        with self.assertRaises(ValidationError):
            svc.cancel_transaction(t, self.a)

    def test_settled_transaction_protected_from_silent_edits(self):
        t = self.tx(amount="100")
        self.pay(t, "60")
        t = Tx.objects.get(pk=t.pk)
        t.planned_amount = Dc("50")
        with self.assertRaises(ValidationError):
            svc.save_transaction(t, self.a)
        t = Tx.objects.get(pk=t.pk)
        t.kind = Kind.INCOME
        with self.assertRaises(ValidationError):
            svc.save_transaction(t, self.a)

    def test_changes_are_logged(self):
        t = self.tx(amount="100", due=self.today)
        t = Tx.objects.get(pk=t.pk)
        t.planned_amount = Dc("120")
        t.due_date = self.today + timedelta(days=5)
        t.category = self.p.finance_categories.get(name="Hospedagem")
        svc.save_transaction(t, self.a)
        fields = set(t.changes.values_list("field", flat=True))
        self.assertTrue({"planned_amount", "due_date", "category"} <= fields)

    def test_settlement_account_currency_and_owner(self):
        usd = FinancialAccount.objects.create(owner=self.a, name="USD", currency="USD")
        t = self.tx()
        with self.assertRaises(ValidationError):
            svc.settle(t, self.a, "10", account=usd)
        alien = FinancialAccount.objects.create(owner=self.b, name="Alheia")
        with self.assertRaises(ValidationError):
            svc.settle(t, self.a, "10", account=alien)

    def test_refund_of_expense_reduces_expenses(self):
        t = self.tx(amount="100")
        self.pay(t)
        svc.create_refund(t, self.a, "30")
        i = self.ind()
        self.assertEqual(i["paid"], Dc("70"))
        self.assertEqual(i["balance"], Dc("-70"))
        with self.assertRaises(ValidationError):
            svc.create_refund(t, self.a, "80")

    def test_refund_of_income_reduces_income(self):
        t = self.tx(Kind.INCOME, "200")
        self.pay(t)
        svc.create_refund(t, self.a, "50")
        i = self.ind()
        self.assertEqual((i["received"], i["balance"]), (Dc("150"), Dc("150")))


class IndicatorTests(Base):
    def test_realized_vs_pending_and_result(self):
        inc = self.tx(Kind.INCOME, "500", title="Venda")
        self.pay(inc, "300")
        exp = self.tx(Kind.EXPENSE, "120")
        self.pay(exp, "20")
        i = self.ind()
        self.assertEqual((i["received"], i["paid"], i["result"]), (Dc("300"), Dc("20"), Dc("280")))
        self.assertEqual((i["receivable"], i["payable"]), (Dc("200"), Dc("100")))
        self.assertEqual(i["balance"], Dc("280"))
        self.assertEqual(i["projected_balance"], Dc("380"))  # 280 + 200 - 100

    def test_contributions_withdrawals_in_balance_not_result(self):
        self.pay(self.tx(Kind.CONTRIBUTION, "1000"))
        self.pay(self.tx(Kind.WITHDRAWAL, "300"))
        i = self.ind()
        self.assertEqual((i["result"], i["received"], i["paid"]), (0, 0, 0))
        self.assertEqual((i["contributions"], i["withdrawals"], i["balance"]), (Dc("1000"), Dc("300"), Dc("700")))

    def test_opening_balance_and_canceled_ignored(self):
        self.p.finance_opening_balance = Dc("50")
        self.p.save()
        self.pay(self.tx(Kind.INCOME, "10"))
        c = self.tx(Kind.EXPENSE, "999")
        svc.cancel_transaction(c, self.a)
        i = self.ind()
        self.assertEqual(i["balance"], Dc("60"))
        self.assertEqual(i["payable"], 0)

    def test_transfer_is_not_income_expense_nor_project_balance(self):
        a1 = FinancialAccount.objects.create(owner=self.a, name="Banco", opening_balance=Dc("1000"))
        a2 = FinancialAccount.objects.create(owner=self.a, name="Carteira")
        t = self.tx(Kind.TRANSFER, "200", account=a1, to_account=a2)
        self.pay(t, account=a1)
        i = self.ind()
        self.assertEqual((i["received"], i["paid"], i["balance"], i["payable"]), (0, 0, 0, 0))

    def test_overdue_and_period_filters(self):
        self.pay(self.tx(Kind.EXPENSE, "40", due=self.today.replace(day=1)))
        late = self.tx(Kind.EXPENSE, "60", due=self.today - timedelta(days=40))
        i = self.ind()
        self.assertEqual(i["overdue_payable"], Dc("60"))
        self.assertEqual(i["paid"], Dc("40"))
        old = svc.indicators(self.a, [self.p], self.today - timedelta(days=60), self.today - timedelta(days=30), "BRL")
        self.assertEqual(old["paid"], 0)
        del late

    def test_currencies_never_mixed(self):
        self.p2.finance_currency = "USD"
        self.p2.save()
        self.pay(self.tx(Kind.INCOME, "100"))
        usd = self.tx(Kind.INCOME, "999", project=self.p2, currency="USD")
        svc.settle(usd, self.a, "999")
        brl_i = svc.indicators(self.a, [self.p, self.p2], *svc.period_bounds("mes"), "BRL")
        usd_i = svc.indicators(self.a, [self.p, self.p2], *svc.period_bounds("mes"), "USD")
        self.assertEqual((brl_i["received"], usd_i["received"]), (Dc("100"), Dc("999")))

    def test_budget_available_uses_project_budgets_without_double_count(self):
        s, e = svc.period_bounds("mes")
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="Geral", amount=Dc("1000"), start_date=s, end_date=e)
        cat = self.p.finance_categories.get(name="Hospedagem")
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="Hospedagem", amount=Dc("300"), start_date=s, end_date=e, category=cat)
        self.pay(self.tx(Kind.EXPENSE, "100", category=cat))
        self.tx(Kind.EXPENSE, "50")
        i = self.ind()
        self.assertEqual(i["budget_total"], Dc("1000"))  # orçamentos por categoria não são somados
        self.assertEqual((i["budget_available"], i["budget_available_projected"]), (Dc("900"), Dc("850")))
        self.assertIsNone(svc.indicators(self.a, [self.p2], s, e, "BRL")["budget_available"])

    def test_category_filter_includes_children(self):
        parent = self.p.finance_categories.get(name="Infraestrutura")
        child = FinancialCategory.objects.create(owner=self.a, project=self.p, name="Servidores", parent=parent, kind="expense")
        self.pay(self.tx(Kind.EXPENSE, "10", category=child))
        self.pay(self.tx(Kind.EXPENSE, "5", category=parent))
        s, e = svc.period_bounds("mes")
        self.assertEqual(svc.indicators(self.a, [self.p], s, e, "BRL", parent)["paid"], Dc("15"))
        self.assertEqual(svc.indicators(self.a, [self.p], s, e, "BRL", child)["paid"], Dc("10"))

    def test_by_category_and_series(self):
        cat = self.p.finance_categories.get(name="Hospedagem")
        self.pay(self.tx(Kind.EXPENSE, "80", category=cat))
        self.pay(self.tx(Kind.EXPENSE, "20"))
        rows = svc.by_category(self.a, [self.p], "BRL", "expense", *svc.period_bounds("mes"))
        self.assertEqual([(r["name"], r["total"]) for r in rows], [("Hospedagem", Dc("80")), ("Sem categoria", Dc("20"))])
        series = svc.monthly_series(self.a, [self.p], "BRL", 3)
        self.assertEqual(len(series), 3)
        self.assertEqual(series[-1]["expense"], Dc("100"))


class CashFlowTests(Base):
    def test_cashflow_buckets_opening_closing_and_projection(self):
        first = self.today.replace(day=1)
        self.p.finance_opening_balance = Dc("100")
        self.p.save()
        self.pay(self.tx(Kind.INCOME, "300", due=first), day=first)
        self.pay(self.tx(Kind.EXPENSE, "50", due=first), day=first)
        self.tx(Kind.EXPENSE, "70", due=svc.add_months(first, 1))
        self.tx(Kind.INCOME, "10", due=svc.add_months(first, 1))
        cf = svc.cash_flow(self.a, [self.p], "month", first, svc.add_months(first, 2) - timedelta(days=1), "BRL")
        r0, r1 = cf["rows"][0], cf["rows"][1]
        self.assertEqual((r0["opening"], r0["in_real"], r0["out_real"], r0["closing"]), (Dc("100"), Dc("300"), Dc("50"), Dc("350")))
        self.assertEqual((r1["opening"], r1["in_plan"], r1["out_plan"], r1["projected"]), (Dc("350"), Dc("10"), Dc("70"), Dc("290")))
        self.assertEqual(cf["closing"], Dc("350"))

    def test_daily_weekly_yearly_and_prior_balance(self):
        self.pay(self.tx(Kind.INCOME, "40", due=self.today - timedelta(days=100)), day=self.today - timedelta(days=100))
        for gran, n in (("day", 3), ("week", None), ("year", 1)):
            cf = svc.cash_flow(self.a, [self.p], gran, self.today.replace(month=1, day=1) if gran == "year" else self.today - timedelta(days=2),
                               self.today if gran != "year" else self.today.replace(month=12, day=31), "BRL")
            if n:
                self.assertEqual(len(cf["rows"]), n)
        cf = svc.cash_flow(self.a, [self.p], "day", self.today - timedelta(days=2), self.today, "BRL")
        self.assertEqual(cf["opening"], Dc("40"))


class BudgetTests(Base):
    def budget(self, **kw):
        s, e = svc.period_bounds("mes")
        kw.setdefault("amount", Dc("1000"))
        return FinancialBudget.objects.create(owner=self.a, project=self.p, name=kw.pop("name", "B"), start_date=s, end_date=e, **kw)

    def test_status_numbers_and_alert_levels(self):
        b = self.budget(amount=Dc("1000"))
        self.pay(self.tx(Kind.EXPENSE, "760"))
        self.tx(Kind.EXPENSE, "100")
        s = svc.budget_status(b)
        self.assertEqual((s["realized"], s["committed"], s["available"], s["available_projected"]), (Dc("760"), Dc("100"), Dc("240"), Dc("140")))
        self.assertEqual((s["pct"], s["level"], s["exceeded"]), (Dc("76.00"), 75, False))
        self.pay(self.tx(Kind.EXPENSE, "300"))
        s = svc.budget_status(b)
        self.assertTrue(s["exceeded"])
        self.assertEqual(s["level"], 100)
        self.assertGreater(s["projection"], 0)

    def test_custom_levels(self):
        b = self.budget(alert_levels="10, 20")
        self.assertEqual(b.levels, [10, 20])
        self.pay(self.tx(Kind.EXPENSE, "150"))
        self.assertEqual(svc.budget_status(b)["level"], 10)

    def test_scope_category_epic_overlap_not_double_counted(self):
        e = Epic.objects.create(owner=self.a, project=self.p, name="E", status=epic_svc.default_status(self.p))
        cat = self.p.finance_categories.get(name="Hospedagem")
        all_b, cat_b, epic_b = self.budget(name="todos"), self.budget(name="cat", category=cat), self.budget(name="epico", epic=e)
        self.pay(self.tx(Kind.EXPENSE, "100", category=cat, epic=e))
        self.pay(self.tx(Kind.EXPENSE, "40"))
        self.assertEqual(svc.budget_status(all_b)["realized"], Dc("140"))
        self.assertEqual(svc.budget_status(cat_b)["realized"], Dc("100"))
        self.assertEqual(svc.budget_status(epic_b)["realized"], Dc("100"))

    def test_does_not_block_unless_explicit(self):
        b = self.budget(amount=Dc("50"))
        self.tx(Kind.EXPENSE, "500")  # sem bloqueio: apenas alerta
        self.assertTrue(svc.budget_status(b)["committed"] > b.amount)
        b.block_on_exceed = True
        b.save()
        with self.assertRaises(ValidationError):
            self.tx(Kind.EXPENSE, "10")

    def test_budget_form_validation(self):
        r = self.client.post(self.url("budget_create"), {"name": "X", "amount": "0", "currency": "BRL", "start_date": "2026-05-10",
                                                          "end_date": "2026-05-01", "alert_levels": "abc", "status": "active"})
        self.assertContains(r, "anterior ao início")
        self.assertContains(r, "maior que zero")
        self.assertContains(r, "números inteiros")
        self.assertEqual(FinancialBudget.objects.count(), 0)


class EpicIntegrationTests(Base):
    def setUp(self):
        super().setUp()
        self.e1 = Epic.objects.create(owner=self.a, project=self.p, name="E1", status=epic_svc.default_status(self.p))
        self.e2 = Epic.objects.create(owner=self.a, project=self.p, name="E2", status=epic_svc.default_status(self.p))

    def test_epic_cost_via_epic_and_via_task_single_count(self):
        task = Task.objects.create(owner=self.a, project=self.p, epic=self.e1, title="t")
        self.pay(self.tx(Kind.EXPENSE, "100", epic=self.e1))
        self.pay(self.tx(Kind.EXPENSE, "50", task=task))
        both = self.tx(Kind.EXPENSE, "10", task=task, epic=self.e2)  # conflito: prevalece o épico da tarefa
        self.pay(both)
        f1, f2 = svc.epic_finance(self.a, self.e1), svc.epic_finance(self.a, self.e2)
        self.assertEqual(f1["cost"], Dc("160"))
        self.assertEqual(f2["cost"], 0)
        self.assertEqual(len(f1["transactions"]), 3)

    def test_moving_task_moves_cost(self):
        task = Task.objects.create(owner=self.a, project=self.p, epic=self.e1, title="t")
        self.pay(self.tx(Kind.EXPENSE, "70", task=task))
        epic_svc.move_task(task, self.e2, self.a)
        self.assertEqual((svc.epic_finance(self.a, self.e1)["cost"], svc.epic_finance(self.a, self.e2)["cost"]), (0, Dc("70")))

    def test_epic_finance_numbers(self):
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="B", amount=Dc("500"), epic=self.e1,
                                       start_date=self.today, end_date=self.today + timedelta(days=30))
        self.pay(self.tx(Kind.EXPENSE, "100", epic=self.e1))
        self.tx(Kind.EXPENSE, "40", epic=self.e1)
        self.pay(self.tx(Kind.INCOME, "300", epic=self.e1))
        f = svc.epic_finance(self.a, self.e1)
        self.assertEqual((f["budget"], f["cost"], f["pending_cost"], f["income"], f["balance"], f["available"]),
                         (Dc("500"), Dc("100"), Dc("40"), Dc("300"), Dc("200"), Dc("360")))

    def test_cost_by_epic_and_tab_visibility(self):
        self.pay(self.tx(Kind.EXPENSE, "30", epic=self.e1))
        rows = svc.cost_by_epic(self.a, self.p)
        self.assertEqual((rows[0]["epic"], rows[0]["cost"]), (self.e1, Dc("30")))
        r = self.client.get(self.e1.get_absolute_url() + "?aba=financeiro")
        self.assertContains(r, "Orçamento previsto")
        self.assertContains(r, "R$ 30,00")
        self.p.finance_enabled = False
        self.p.save()
        r = self.client.get(self.e1.get_absolute_url() + "?aba=financeiro")
        self.assertNotContains(r, "Orçamento previsto")

    def test_milestone_link(self):
        m = Milestone.objects.create(owner=self.a, project=self.p, name="Go", due_date=self.today)
        t = self.tx(milestone=m)
        self.assertEqual(t.milestone, m)


class RecurrenceTests(Base):
    def rec(self, **kw):
        d = dict(owner=self.a, project=self.p, kind="expense", title="Hospedagem", amount=Dc("30"), start_date=self.today.replace(day=1),
                 frequency="monthly", occurrences=4)
        d.update(kw)
        return FinancialRecurrence.objects.create(**d)

    def test_idempotent_generation(self):
        r = self.rec()
        self.assertEqual(svc.ensure_occurrences(r), 4)
        self.assertEqual(svc.ensure_occurrences(r), 0)
        self.assertEqual(svc.ensure_project_occurrences(self.p), 0)
        self.assertEqual(r.transactions.count(), 4)

    def test_frequencies_and_due_day(self):
        start = date(2026, 1, 31)
        self.assertEqual(svc.due_for(start, 1, "monthly"), date(2026, 2, 28))
        self.assertEqual(svc.due_for(start, 1, "quarterly"), date(2026, 4, 30))
        self.assertEqual(svc.due_for(start, 1, "semiannual"), date(2026, 7, 31))
        self.assertEqual(svc.due_for(start, 1, "annual"), date(2027, 1, 31))
        self.assertEqual(svc.due_for(start, 2, "weekly"), date(2026, 2, 14))
        self.assertEqual(svc.due_for(start, 2, "custom", 10), date(2026, 2, 20))
        self.assertEqual(svc.due_for(date(2026, 1, 5), 1, "monthly", due_day=15), date(2026, 2, 15))
        self.assertEqual(svc.due_for(date(2026, 1, 20), 0, "monthly", due_day=15), date(2026, 2, 15))

    def test_end_date_limits_and_unbounded_has_horizon(self):
        r = self.rec(occurrences=None, end_date=self.today.replace(day=1) + timedelta(days=70))
        svc.ensure_occurrences(r)
        self.assertEqual(r.transactions.count(), 3)
        r2 = self.rec(title="Sem fim", occurrences=None)
        svc.ensure_occurrences(r2)
        self.assertTrue(12 <= r2.transactions.count() <= 14)

    def test_cancel_future_keeps_realized_history(self):
        r = self.rec(start_date=self.today - timedelta(days=60), occurrences=6)
        svc.ensure_occurrences(r)
        past = r.transactions.order_by("sequence").first()
        self.pay(past, day=self.today)
        n = svc.cancel_future(r, self.a, self.today)
        r.refresh_from_db()
        self.assertFalse(r.active)
        self.assertGreaterEqual(n, 1)
        past.refresh_from_db()
        self.assertEqual(past.status, Status.SETTLED)
        self.assertTrue(r.transactions.filter(status=Status.CANCELED).exists())
        self.assertEqual(svc.ensure_occurrences(r), 0)  # encerrada: não regenera

    def test_installments_sum_and_idempotence(self):
        plan = FinancialInstallment.objects.create(owner=self.a, project=self.p, title="Notebook", total_amount=Dc("1000.00"), count=3,
                                                   first_due=self.today, frequency="monthly")
        txs = svc.create_installments(self.a, plan)
        self.assertEqual([t.planned_amount for t in txs], [Dc("333.33"), Dc("333.33"), Dc("333.34")])
        self.assertEqual(sum(t.planned_amount for t in txs), Dc("1000.00"))
        svc.create_installments(self.a, plan)
        self.assertEqual(plan.transactions.count(), 3)
        self.assertEqual(txs[1].title, "Notebook (2/3)")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tx.objects.create(owner=self.a, project=self.p, kind="expense", title="dup", planned_amount=1, installment=plan, sequence=0,
                              competence_date=self.today)

    def test_installment_and_recurrence_forms(self):
        r = self.client.post(self.url("installment_create"), {"kind": "expense", "title": "Curso", "total_amount": "100,00", "count": "3",
                                                              "currency": "BRL", "first_due": self.today.isoformat(), "frequency": "monthly"})
        self.assertEqual(Tx.objects.filter(title__startswith="Curso").count(), 3)
        r = self.client.post(self.url("recurrence_create"), {"kind": "expense", "title": "SaaS", "amount": "9,90", "currency": "BRL",
                                                             "frequency": "monthly", "start_date": self.today.isoformat(), "occurrences": "3", "is_subscription": "on"})
        self.assertEqual(Tx.objects.filter(title="SaaS").count(), 3)
        bad = self.client.post(self.url("installment_create"), {"kind": "expense", "title": "X", "total_amount": "10", "count": "1", "currency": "BRL",
                                                                "first_due": self.today.isoformat(), "frequency": "monthly"})
        self.assertContains(bad, "Entre 2 e 120")


class ViewTests(Base):
    def post_tx(self, **kw):
        data = {"kind": "expense", "title": "Domínio", "planned_amount": "49,90", "currency": "BRL", "competence_date": self.today.isoformat(),
                "due_date": self.today.isoformat(), "status": "pending", "tags_text": "site, anual"}
        data.update(kw)
        return self.client.post(self.url("tx_create"), data)

    def test_create_edit_duplicate_cancel_flow(self):
        r = self.post_tx()
        t = Tx.objects.get(title="Domínio")
        self.assertRedirects(r, self.url("tx_list"))
        self.assertEqual((t.planned_amount, t.owner, sorted(x.name for x in t.tags.all())), (Dc("49.90"), self.a, ["anual", "site"]))
        r = self.client.post(self.url("tx_edit", t.pk), {"kind": "expense", "title": "Domínio .com", "planned_amount": "59,90", "currency": "BRL",
                                                         "competence_date": self.today.isoformat(), "due_date": self.today.isoformat(), "status": "pending"})
        t.refresh_from_db()
        self.assertEqual((t.title, t.planned_amount), ("Domínio .com", Dc("59.90")))
        self.assertTrue(t.changes.filter(field="planned_amount").exists())
        self.client.post(self.url("tx_duplicate", t.pk))
        self.assertTrue(Tx.objects.filter(title="Domínio .com (cópia)").exists())
        self.client.post(self.url("tx_cancel", t.pk))
        t.refresh_from_db()
        self.assertEqual(t.status, Status.CANCELED)

    def test_quick_form_modal_and_settle_now(self):
        r = self.client.get(self.url("tx_create") + "?tipo=income", HTTP_HX_REQUEST="true")
        self.assertContains(r, 'class="fin-form"')
        self.assertNotContains(r, "<html")
        r = self.post_tx(kind="income", title="Venda", settle_now="on")
        t = Tx.objects.get(title="Venda")
        self.assertEqual(t.status, Status.SETTLED)
        r = self.client.post(self.url("tx_create"), {"kind": "expense", "title": "", "planned_amount": "0", "competence_date": self.today.isoformat()},
                             HTTP_HX_REQUEST="true")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "obrigatório")

    def test_invalid_values_and_foreign_links_rejected(self):
        self.post_tx(planned_amount="abc")
        self.post_tx(planned_amount="-5")
        e2 = Epic.objects.create(owner=self.a, project=self.p2, name="X", status=epic_svc.default_status(self.p2))
        self.post_tx(epic=e2.pk)
        self.assertFalse(Tx.objects.exists())

    def test_settle_endpoint_partial_and_errors(self):
        t = self.tx(amount="100")
        self.client.post(self.url("tx_settle", t.pk), {"amount": "40,00", "date": self.today.isoformat()})
        t.refresh_from_db()
        self.assertEqual(t.settled_amount, Dc("40"))
        r = self.client.post(self.url("tx_settle", t.pk), {"amount": "70", "date": self.today.isoformat()}, follow=True)
        self.assertContains(r, "excede")
        self.client.post(self.url("tx_settle", t.pk), {"amount": "60", "date": self.today.isoformat(), "next": self.url("payables")})
        t.refresh_from_db()
        self.assertEqual(t.status, Status.SETTLED)

    def test_all_pages_render(self):
        e = Epic.objects.create(owner=self.a, project=self.p, name="E", status=epic_svc.default_status(self.p))
        t = self.tx(Kind.EXPENSE, "10", epic=e)
        self.pay(t, "5")
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="B", amount=Dc("100"), start_date=self.today, end_date=self.today + timedelta(days=5))
        for name, args in (("dashboard", ()), ("tx_list", ()), ("incomes", ()), ("expenses", ()), ("payables", ()), ("receivables", ()),
                           ("cashflow", ()), ("budgets", ()), ("budget_create", ()), ("categories", ()), ("category_create", ()), ("accounts", ()),
                           ("account_create", ()), ("recurrences", ()), ("recurrence_create", ()), ("installment_create", ()), ("reports", ()),
                           ("settings", ()), ("import", ()), ("tx_detail", (t.pk,)), ("tx_edit", (t.pk,)), ("tx_create", ())):
            r = self.client.get(self.url(name, *args))
            self.assertEqual(r.status_code, 200, name)
        for q in ("?periodo=tudo", "?status=atrasado", "?tipo=income", "?categoria=1&epico=1"):
            self.assertEqual(self.client.get(self.url("dashboard") + q).status_code, 200, q)
            self.assertEqual(self.client.get(self.url("tx_list") + q).status_code, 200, q)
        for g in ("day", "week", "month", "year"):
            self.assertEqual(self.client.get(self.url("cashflow") + f"?granularidade={g}").status_code, 200)
        for f in ("abertas", "hoje", "7d", "30d", "atrasados", "parciais", "liquidados"):
            self.assertEqual(self.client.get(self.url("payables") + f"?filtro={f}").status_code, 200, f)

    def test_obligation_filters(self):
        today = self.today
        spec = {"hoje": self.tx(due=today, title="hoje"), "7d": self.tx(due=today + timedelta(days=5), title="sete"),
                "30d": self.tx(due=today + timedelta(days=20), title="trinta"), "atrasados": self.tx(due=today - timedelta(days=2), title="late")}
        part = self.tx(due=today + timedelta(days=90), title="parcial")
        self.pay(part, "1")
        done = self.tx(title="quitada")
        self.pay(done)
        from . import selectors
        names = lambda f: {t.title for t in selectors.obligations(self.a, self.p, False, f)}  # noqa: E731
        self.assertEqual(names("hoje"), {"hoje"})
        self.assertEqual(names("7d"), {"hoje", "sete"})
        self.assertEqual(names("30d"), {"hoje", "sete", "trinta"})
        self.assertEqual(names("atrasados"), {"late"})
        self.assertEqual(names("parciais"), {"parcial"})
        self.assertEqual(names("liquidados"), {"quitada"})
        self.assertNotIn("quitada", names("abertas"))
        self.assertEqual(len(spec), 4)

    def test_receivables_only_income(self):
        self.tx(Kind.INCOME, title="cliente")
        self.tx(Kind.EXPENSE, title="conta")
        r = self.client.get(self.url("receivables"))
        self.assertContains(r, "cliente")
        self.assertNotContains(r, ">conta<")

    def test_isolation_and_module_toggle(self):
        pb = Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"), finance_enabled=True)
        tb = Tx.objects.create(owner=self.b, project=pb, kind="expense", title="Alheia", planned_amount=5, competence_date=self.today)
        for name in ("dashboard", "tx_list", "budgets", "categories", "reports", "settings", "payables"):
            self.assertEqual(self.client.get(self.url(name, p=pb)).status_code, 404, name)
        self.assertEqual(self.client.get(self.url("tx_detail", tb.pk, p=pb)).status_code, 404)
        mine = self.tx()
        self.assertEqual(self.client.get(self.url("tx_detail", mine.pk, p=self.p2)).status_code, 404)  # outro projeto meu
        self.assertEqual(self.client.post(self.url("tx_settle", tb.pk, p=pb), {"amount": "1", "date": self.today.isoformat()}).status_code, 404)
        self.assertEqual(self.client.post(self.url("tx_cancel", mine.pk, p=self.p2)).status_code, 404)
        self.p.finance_enabled = False
        self.p.save()
        self.assertEqual(self.client.get(self.url("dashboard")).status_code, 404)
        self.assertTrue(Tx.objects.filter(pk=mine.pk).exists())  # dados preservados
        labels = [m["label"] for m in self.client.get(self.p.get_absolute_url()).context["ws_modules"]]
        self.assertNotIn("Financeiro", labels)
        self.p.finance_enabled = True
        self.p.save()
        labels = [m["label"] for m in self.client.get(self.p.get_absolute_url()).context["ws_modules"]]
        self.assertIn("Financeiro", labels)
        self.assertEqual(Tx.objects.filter(pk=mine.pk).count(), 1)
        self.client.logout()
        self.assertEqual(self.client.get(self.url("dashboard")).status_code, 302)

    def test_categories_accounts_crud(self):
        self.client.post(self.url("category_create"), {"name": "Brindes", "kind": "expense", "color": "#112233", "icon": "gift", "active": "on"})
        c = FinancialCategory.objects.get(name="Brindes")
        self.assertEqual((c.project, c.owner), (self.p, self.a))
        self.client.post(self.url("category_toggle", c.pk))
        c.refresh_from_db()
        self.assertFalse(c.active)
        dup = self.client.post(self.url("category_create"), {"name": "Brindes", "kind": "expense", "color": "#112233", "icon": "gift"})
        self.assertEqual(FinancialCategory.objects.filter(name="Brindes").count(), 1)
        self.assertContains(dup, "Já existe uma categoria")
        self.client.post(self.url("account_create"), {"name": "Nubank", "kind": "bank", "currency": "BRL", "opening_balance": "1.000,00", "institution": "X", "active": "on"})
        acc = FinancialAccount.objects.get(name="Nubank")
        self.assertEqual((acc.owner, acc.opening_balance), (self.a, Dc("1000.00")))
        r = self.client.get(self.url("accounts"))
        self.assertContains(r, "Nubank")

    def test_account_balances_shared_vs_project(self):
        acc = FinancialAccount.objects.create(owner=self.a, name="Compartilhada", opening_balance=Dc("1000"))
        self.pay(self.tx(Kind.INCOME, "200", account=acc), account=acc)
        self.pay(self.tx(Kind.EXPENSE, "50", project=self.p2, account=acc), account=acc)
        r = self.client.get(self.url("accounts"))
        row = next(x for x in r.context["rows"] if x["a"] == acc)
        self.assertEqual((row["real"], row["project_share"]), (Dc("1150"), Dc("200")))

    def test_account_restricted_to_authorized_projects(self):
        acc = FinancialAccount.objects.create(owner=self.a, name="So P2")
        acc.projects.add(self.p2)
        from . import selectors
        self.assertNotIn(acc, selectors.accounts_for(self.a, self.p))
        self.assertIn(acc, selectors.accounts_for(self.a, self.p2))
        r = self.post_tx(account=acc.pk)
        self.assertFalse(Tx.objects.filter(title="Domínio").exists())

    def test_attachments_private_and_validated(self):
        t = self.tx()
        f = SimpleUploadedFile("nota.pdf", b"%PDF-1.4 conteudo", content_type="application/pdf")
        self.client.post(self.url("attachment_add", t.pk), {"file": f})
        a = t.attachments.get()
        r = self.client.get(self.url("attachment_download", t.pk, a.pk))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(b"".join(r.streaming_content), b"%PDF-1.4 conteudo")
        self.assertIn("attachment", r["Content-Disposition"])
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.client.post(self.url("attachment_add", t.pk), {"file": SimpleUploadedFile("x.exe", b"MZ")})
        self.client.post(self.url("attachment_add", t.pk), {"file": SimpleUploadedFile("big.pdf", b"0" * (5 * 1024 * 1024 + 1))})
        self.assertEqual(t.attachments.count(), 1)
        self.client.logout()
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(self.url("attachment_download", t.pk, a.pk)).status_code, 404)

    def test_preferences_and_settings(self):
        r = self.client.post(self.url("settings"), {"p-finance_currency": "USD", "p-finance_opening_balance": "10,50", "n-notify_due": "on", "n-notify_days": "5", "n-hide_values": "on"})
        self.p.refresh_from_db()
        self.assertEqual((self.p.finance_currency, self.p.finance_opening_balance), ("USD", Dc("10.50")))
        pref = svc.preferences(self.a)
        self.assertTrue(pref.hide_values)
        self.assertFalse(pref.notify_budget)
        self.assertEqual(pref.notify_days, 5)


class ReportExportImportTests(Base):
    def setUp(self):
        super().setUp()
        cat = self.p.finance_categories.get(name="Hospedagem")
        self.pay(self.tx(Kind.EXPENSE, "80", category=cat, title="=cmd|' /C calc'!A0"))
        self.pay(self.tx(Kind.INCOME, "300", title="Venda"))
        self.tx(Kind.EXPENSE, "20")

    def test_every_report_builds_and_exports(self):
        s, e = reports.default_range()
        for key, _ in reports.REPORTS:
            rep = reports.build(self.a, key, [self.p], s, e, "BRL")
            self.assertTrue(rep["columns"], key)
            for fmt, (fn, ctype) in exports.FORMATS.items():
                self.assertTrue(fn(rep), (key, fmt))
        r = self.client.get(self.url("reports") + "?relatorio=categorias&formato=xlsx")
        self.assertEqual(r["Content-Type"], exports.FORMATS["xlsx"][1])
        self.assertTrue(r.content.startswith(b"PK"))
        self.assertTrue(self.client.get(self.url("reports") + "?relatorio=fluxo_caixa&formato=pdf").content.startswith(b"%PDF"))
        self.assertContains(self.client.get(self.url("reports") + "?relatorio=resultado"), "não constitui demonstração contábil")

    def test_csv_values_and_formula_injection_guard(self):
        s, e = reports.default_range()
        rep = reports.build(self.a, "contas", [self.p], s, e, "BRL")
        data = exports.to_csv(rep).decode("utf-8-sig")
        self.assertIn("20,00", data)
        rep["rows"].append(["P", "x", "=1+1", None, Dc("1"), Dc("0"), Dc("1"), "ok"])
        self.assertIn("'=1+1", exports.to_csv(rep).decode("utf-8-sig"))
        import io
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(exports.to_xlsx(rep)))
        self.assertIn("xl/worksheets/sheet1.xml", z.namelist())
        self.assertIn("'=1+1", z.read("xl/worksheets/sheet1.xml").decode())

    def test_report_totals_match_indicators(self):
        s, e = svc.period_bounds("mes")
        rep = reports.build(self.a, "resultado", [self.p], s, e, "BRL")
        vals = dict((r[0], r[1]) for r in rep["rows"])
        i = svc.indicators(self.a, [self.p], s, e, "BRL")
        self.assertEqual((vals["Receitas recebidas (caixa)"], vals["Despesas pagas (caixa)"], vals["Resultado operacional (caixa)"]),
                         (i["received"], i["paid"], i["result"]))

    def csv_file(self, text):
        return SimpleUploadedFile("m.csv", text.encode("utf-8"), content_type="text/csv")

    def test_import_flow_preview_duplicates_errors(self):
        d = self.today.strftime("%d/%m/%Y")
        text = f"Data;Descrição;Valor;Categoria\n{d};Hospedagem nova;R$ 1.234,56;Hospedagem\n{d};Venda;300,00;\nxx;Ruim;10;\n{d};Zero;0;\n{d};Cat?;5;Inexistente\n"
        r = self.client.post(self.url("import"), {"action": "upload", "file": self.csv_file(text)})
        self.assertContains(r, "Mapeamento de colunas")
        m = {"map_title": 1, "map_amount": 2, "map_date": 0, "map_category": 3, "default_kind": "expense", "action": "preview"}
        r = self.client.post(self.url("import"), m)
        self.assertContains(r, "Prévia")
        self.assertContains(r, "data inválida")
        self.assertContains(r, "valor zerado")
        before = Tx.objects.count()
        r = self.client.post(self.url("import"), {**m, "action": "confirm"})
        self.assertContains(r, "Importação concluída")
        self.assertEqual(Tx.objects.count(), before + 3)
        t = Tx.objects.get(title="Hospedagem nova")
        self.assertEqual((t.planned_amount, t.category.name, t.kind, t.project), (Dc("1234.56"), "Hospedagem", Kind.EXPENSE, self.p))
        # reimportar: tudo vira possível duplicidade e nada é criado
        self.client.post(self.url("import"), {"action": "upload", "file": self.csv_file(text)})
        r = self.client.post(self.url("import"), {**m, "action": "confirm"})
        self.assertEqual(Tx.objects.count(), before + 3)
        self.assertContains(r, "ignorada")

    def test_import_requires_mapping_and_valid_file(self):
        r = self.client.post(self.url("import"), {"action": "upload", "file": self.csv_file("so cabecalho\n")}, follow=True)
        self.assertContains(r, "precisa de um cabeçalho")
        self.client.post(self.url("import"), {"action": "upload", "file": self.csv_file("a;b\n1;2\n")})
        r = self.client.post(self.url("import"), {"action": "preview", "map_title": 0})
        self.assertContains(r, "Mapeie as colunas obrigatórias")

    def test_import_sign_mode_and_settled_and_ofx(self):
        text = f"data,valor,historico,situacao\n{self.today:%Y-%m-%d},-50.00,Mercado,pago\n{self.today:%Y-%m-%d},80.00,Cliente,recebido\n"
        headers, rows = importer.parse_csv(text)
        items = importer.preview(self.a, self.p, headers, rows, importer.guess_mapping(headers), "auto")
        self.assertEqual([(i["kind"], i["amount"]) for i in items], [(Kind.EXPENSE, Dc("50.00")), (Kind.INCOME, Dc("80.00"))])
        created, _ = importer.commit(self.a, self.p, items)
        self.assertEqual(created, 2)
        self.assertEqual(Tx.objects.filter(title="Mercado", status=Status.SETTLED).count(), 1)
        ofx = "<OFX><STMTTRN><DTPOSTED>20260110<TRNAMT>-12.30<FITID>A1<NAME>Padaria</STMTTRN><STMTTRN><DTPOSTED>20260111<TRNAMT>5.00<FITID>A2<MEMO>Pix</STMTTRN></OFX>"
        h, rws = importer.parse_ofx(ofx)
        its = importer.preview(self.a, self.p, h, rws, importer.guess_mapping(h), "auto")
        self.assertEqual([(i["title"], i["external_id"]) for i in its], [("Padaria", "A1"), ("Pix", "A2")])
        importer.commit(self.a, self.p, its)
        again = importer.preview(self.a, self.p, h, rws, importer.guess_mapping(h), "auto")
        self.assertTrue(all(i["duplicate"] for i in again))


class BackupTests(Base):
    def test_roundtrip_to_other_user_and_isolation(self):
        epic = Epic.objects.create(owner=self.a, project=self.p, name="Épico", status=epic_svc.default_status(self.p))
        shared = FinancialAccount.objects.create(owner=self.a, name="Compartilhada", opening_balance=Dc("5000"))
        shared.projects.add(self.p, self.p2)
        own = FinancialAccount.objects.create(owner=self.a, name="Só deste", opening_balance=Dc("100"))
        own.projects.add(self.p)
        t = self.tx(Kind.EXPENSE, "100", epic=epic, account=shared, category=self.p.finance_categories.get(name="Hospedagem"))
        self.pay(t, "40", account=shared)
        inc = self.tx(Kind.INCOME, "50", account=own)
        self.pay(inc, account=own)
        svc.create_refund(inc, self.a, "10")
        t.attachments.create(owner=self.a, name="n.txt", size=3, file=SimpleUploadedFile("n.txt", b"abc"))
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="B", amount=Dc("9"), start_date=self.today, end_date=self.today, epic=epic)
        rec = FinancialRecurrence.objects.create(owner=self.a, project=self.p, kind="expense", title="R", amount=Dc("1"), start_date=self.today, occurrences=2)
        svc.ensure_occurrences(rec)
        self.tx(Kind.EXPENSE, "777", project=self.p2, title="Outro projeto", account=shared)
        data = backup.export_project(self.a, self.p)
        raw = json.dumps(data)
        self.assertNotIn("Outro projeto", raw)  # nada de outros projetos
        accounts = {a["name"]: a["opening_balance"] for a in data["accounts"]}
        self.assertEqual(accounts["Compartilhada"], "0.00")  # saldo de conta compartilhada não é exposto
        self.assertEqual(accounts["Só deste"], "100.00")
        self.assertEqual(data["transactions"][0]["uid"] in raw, True)
        pb = Project.objects.create(owner=self.b, name="Restaurado", type=ProjectType.objects.get(owner=self.b, name="Empreendedorismo"), finance_enabled=True)
        data2 = json.loads(raw)
        with self.assertRaises(ValidationError):
            backup.restore_project(self.b, pb, {"neo_finance_backup": 99})
        # mesmo banco: uid já existe -> ignorado (idempotente)
        res = backup.restore_project(self.a, self.p, data2)
        self.assertEqual(res["created"], 0)
        self.assertGreater(res["skipped"], 0)
        # restauração real: apaga e restaura
        n_tx = Tx.objects.filter(project=self.p).count()
        total_before = svc.realized(self.a, projects=[self.p], currency="BRL")
        FinancialBudget.objects.filter(project=self.p).delete()
        FinancialSettlement.objects.filter(transaction__project=self.p).delete()
        Tx.objects.filter(project=self.p).update(refund_of=None)
        Tx.objects.filter(project=self.p).delete()
        res = backup.restore_project(self.a, self.p, data2)
        self.assertEqual(res["created"], n_tx)
        self.assertEqual(svc.realized(self.a, projects=[self.p], currency="BRL"), total_before)
        t2 = Tx.objects.get(project=self.p, title="Mov", kind="expense", planned_amount=Dc("100"))
        self.assertEqual((t2.settled_amount, t2.status, t2.epic, t2.attachments.count()), (Dc("40.00"), Status.PARTIAL, epic, 1))
        self.assertEqual(Tx.objects.get(project=self.p, kind="refund").refund_of.kind, "income")
        self.assertEqual(backup.validate(self.a, self.p), [])
        self.assertEqual(FinancialBudget.objects.filter(project=self.p, name="B").count(), 1)

    def test_endpoints_download_and_restore(self):
        self.tx(title="Backup me")
        r = self.client.get(self.url("backup"))
        self.assertIn("attachment", r["Content-Disposition"])
        payload = r.content
        Tx.objects.filter(project=self.p).delete()
        r = self.client.post(self.url("restore"), {"file": SimpleUploadedFile("b.json", payload)}, follow=True)
        self.assertContains(r, "Restauração concluída")
        self.assertTrue(Tx.objects.filter(title="Backup me").exists())
        r = self.client.post(self.url("restore"), {"file": SimpleUploadedFile("b.json", b"nao json")}, follow=True)
        self.assertContains(r, "JSON inválido")

    def test_management_commands(self):
        import io
        import os
        from django.core.management import call_command
        self.tx(title="Via comando")
        path = os.path.join(TMP, "b.json")
        call_command("finance_backup", user="a", project=self.p.pk, out=path, stdout=io.StringIO())
        self.assertIn("Via comando", open(path, encoding="utf-8").read())
        out = io.StringIO()
        call_command("finance_backup", user="a", project=self.p.pk, restore=path, stdout=out)
        self.assertIn("skipped", out.getvalue())
        FinancialRecurrence.objects.create(owner=self.a, project=self.p, kind="expense", title="Cmd", amount=Dc("2"), start_date=self.today, occurrences=2)
        call_command("finance_generate", stdout=io.StringIO())
        self.assertEqual(Tx.objects.filter(title="Cmd").count(), 2)


class GlobalIntegrationTests(Base):
    def test_home_widget_numbers_filters_hide_and_isolation(self):
        self.pay(self.tx(Kind.INCOME, "1000"))
        self.pay(self.tx(Kind.EXPENSE, "400"))
        self.tx(Kind.EXPENSE, "100", due=self.today + timedelta(days=3), title="Próxima")
        s, e = svc.period_bounds("mes")
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="Estourado", amount=Dc("100"), start_date=s, end_date=e)
        Project.objects.create(owner=self.b, name="B", type=ProjectType.objects.get(owner=self.b, name="Trabalho"), finance_enabled=True)
        r = self.client.get(reverse("dashboard:home"))
        w = r.context["fin_widget"]
        self.assertEqual((w["ind"]["received"], w["ind"]["paid"], w["ind"]["result"]), (Dc("1000"), Dc("400"), Dc("600")))
        self.assertEqual([x["project"] for x in w["top_costs"]], [self.p])
        self.assertEqual(len(w["exceeded"]), 1)
        self.assertContains(r, "Próxima")
        self.assertContains(r, "R$ 1.000,00")
        self.assertEqual({p.owner_id for p in w["projects"]}, {self.a.pk})
        w2 = self.client.get(reverse("dashboard:home"), {"fin_projeto": self.p2.pk}).context["fin_widget"]
        self.assertEqual(w2["ind"]["received"], 0)
        w3 = self.client.get(reverse("dashboard:home"), {"fin_tipo": self.p.type_id}).context["fin_widget"]
        self.assertEqual(w3["ind"]["received"], Dc("1000"))
        # ocultar valores
        self.client.post(reverse("finance_home:toggle_hide"), {"next": "/"})
        r = self.client.get(reverse("dashboard:home"))
        self.assertContains(r, "R$ ••••")
        self.assertNotContains(r, "R$ 1.000,00")
        self.client.post(reverse("finance_home:toggle_hide"))
        self.assertContains(self.client.get(reverse("dashboard:home")), "R$ 1.000,00")

    def test_widget_absent_without_enabled_projects(self):
        Project.objects.filter(owner=self.a).update(finance_enabled=False)
        r = self.client.get(reverse("dashboard:home"))
        self.assertIsNone(r.context["fin_widget"])
        self.assertNotContains(r, "finance-widget-global")

    def test_calendar_feed_shows_payables_and_receivables(self):
        self.tx(Kind.EXPENSE, "10", title="Conta de luz")
        self.tx(Kind.INCOME, "20", title="Cliente X")
        paid = self.tx(Kind.EXPENSE, "5", title="Já paga")
        self.pay(paid)
        feed = self.client.get(reverse("calendar:feed")).json()
        by = {x["title"]: x["extendedProps"]["state"] if "state" in x["extendedProps"] else None for x in feed}
        luz = next(v for k, v in by.items() if "Conta de luz" in k)
        cli = next(v for k, v in by.items() if "Cliente X" in k)
        self.assertNotEqual(luz, cli)
        self.assertFalse(any("Já paga" in k for k in by))
        self.assertTrue(any(k.startswith("↑") for k in by) and any(k.startswith("↓") for k in by))
        scoped = self.client.get(reverse("calendar:feed"), {"projeto": self.p2.pk}).json()
        self.assertFalse(any("Conta de luz" in x["title"] for x in scoped))
        self.p.finance_enabled = False
        self.p.save()
        self.assertFalse(any("Conta de luz" in x["title"] for x in self.client.get(reverse("calendar:feed")).json()))

    def test_notifications_respect_preferences(self):
        self.tx(Kind.EXPENSE, "10", due=self.today - timedelta(days=2), title="Atrasada")
        self.tx(Kind.EXPENSE, "10", due=self.today + timedelta(days=1), title="Vence logo")
        rec = FinancialRecurrence.objects.create(owner=self.a, project=self.p, kind="expense", title="Netflix", amount=Dc("40"),
                                                 start_date=self.today + timedelta(days=2), occurrences=1, is_subscription=True)
        svc.ensure_occurrences(rec)
        s, e = svc.period_bounds("mes")
        FinancialBudget.objects.create(owner=self.a, project=self.p, name="Estoura", amount=Dc("10"), start_date=s, end_date=e)
        self.pay(self.tx(Kind.EXPENSE, "20", title="Pago"))
        texts = " | ".join(n["text"] for n in svc.notifications(self.a))
        for expected in ("Atrasada", "Vence logo", "Renovação de assinatura: Netflix", "Orçamento excedido"):
            self.assertIn(expected, texts)
        self.assertContains(self.client.get(reverse("dashboard:home")), "Renovação de assinatura")
        pref = svc.preferences(self.a)
        pref.notify_overdue = pref.notify_budget = pref.notify_subscriptions = False
        pref.save()
        texts = " | ".join(n["text"] for n in svc.notifications(self.a))
        self.assertNotIn("Atrasada", texts)
        self.assertNotIn("Orçamento", texts)
        self.assertNotIn("Renovação de assinatura", texts)
        self.assertIn("Vence logo", texts)
        pref.notify_due = False
        pref.save()
        self.assertEqual(svc.notifications(self.a), [])
        self.assertEqual(svc.notifications(self.b), [])

    def test_project_form_toggle_and_regression(self):
        t = ProjectType.objects.get(owner=self.a, name="Pessoal")
        r = self.client.post(reverse("projects:create"), {"name": "Casa", "type": t.pk, "status": "active", "priority": 2, "finance_enabled": "on", "epics_enabled": "on"})
        self.assertTrue(Project.objects.get(name="Casa").finance_enabled)
        r = self.client.post(reverse("projects:create"), {"name": "Sem", "type": t.pk, "status": "active", "priority": 2})
        self.assertFalse(Project.objects.get(name="Sem").finance_enabled)  # opcional por padrão
        self.assertEqual(self.client.get(reverse("tasks:list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 200)
