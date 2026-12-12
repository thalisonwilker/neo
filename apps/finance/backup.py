"""Backup e restauração dos dados financeiros de projetos (JSON versionado).

A exportação é por projeto: só inclui contas realmente usadas, sem expor contas/saldos de outros projetos.
O saldo inicial de uma conta só é exportado quando ela é exclusiva do projeto.
"""
import base64
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Count

from apps.epics.models import Epic, Milestone

from . import services as svc
from .models import (FinancialAccount, FinancialAttachment, FinancialBudget, FinancialCategory, FinancialChange,
                     FinancialInstallment, FinancialRecurrence, FinancialSettlement, FinancialTransaction as Tx)

VERSION = 1


def _s(v):
    return None if v is None else (str(v) if isinstance(v, Decimal) else v.isoformat() if hasattr(v, "isoformat") else v)


def export_project(user, project, with_files=True):
    cats = list(project.finance_categories.filter(owner=user).select_related("parent"))
    txs = list(Tx.objects.filter(owner=user, project=project).select_related("category", "account", "to_account", "epic", "milestone", "refund_of", "recurrence", "installment"))
    account_ids = {t.account_id for t in txs} | {t.to_account_id for t in txs} | set(
        FinancialSettlement.objects.filter(transaction__in=txs).values_list("account_id", flat=True))
    accounts = FinancialAccount.objects.filter(owner=user, pk__in=[a for a in account_ids if a]).annotate(n=Count("projects"))
    data = {"neo_finance_backup": VERSION, "project": {"name": project.name, "currency": project.finance_currency,
                                                       "opening_balance": _s(project.finance_opening_balance)},
            "categories": [{"name": c.name, "description": c.description, "kind": c.kind, "color": c.color, "icon": c.icon,
                            "parent": c.parent.name if c.parent else None, "active": c.active} for c in cats],
            "accounts": [{"name": a.name, "kind": a.kind, "currency": a.currency, "institution": a.institution, "active": a.active,
                          # saldo de conta compartilhada não é exportado
                          "opening_balance": _s(a.opening_balance) if a.projects.count() == 1 and a.n == 1 else "0.00"} for a in accounts],
            "recurrences": [], "installments": [], "transactions": [], "budgets": []}
    for r in project.finance_recurrences.filter(owner=user).select_related("category", "account"):
        data["recurrences"].append({"key": r.pk, "kind": r.kind, "title": r.title, "amount": _s(r.amount), "currency": r.currency,
                                    "category": r.category.name if r.category else None, "account": r.account.name if r.account else None,
                                    "counterparty": r.counterparty, "frequency": r.frequency, "work_project": r.work_project and r.work_project.name, "interval_days": r.interval_days,
                                    "start_date": _s(r.start_date), "end_date": _s(r.end_date), "occurrences": r.occurrences,
                                    "due_day": r.due_day, "is_subscription": r.is_subscription, "active": r.active})
    for i in project.finance_installments.filter(owner=user):
        data["installments"].append({"key": i.pk, "kind": i.kind, "title": i.title, "total_amount": _s(i.total_amount), "count": i.count,
                                     "currency": i.currency, "first_due": _s(i.first_due), "work_project": i.work_project and i.work_project.name, "frequency": i.frequency, "interval_days": i.interval_days})
    for t in txs:
        item = {"uid": str(t.uid), "kind": t.kind, "title": t.title, "description": t.description, "planned_amount": _s(t.planned_amount),
                "currency": t.currency, "category": t.category.name if t.category else None, "competence_date": _s(t.competence_date),
                "due_date": _s(t.due_date), "status": t.status, "payment_method": t.payment_method,
                "account": t.account.name if t.account else None, "to_account": t.to_account.name if t.to_account else None,
                "counterparty": t.counterparty, "epic": t.epic.number if t.epic else None, "milestone": t.milestone.name if t.milestone else None,
                "notes": t.notes, "tags": [x.name for x in t.tags.all()], "recurrence": t.recurrence_id, "installment": t.installment_id,
                "sequence": t.sequence, "work_project": t.work_project and t.work_project.name, "refund_of": str(t.refund_of.uid) if t.refund_of else None, "external_id": t.external_id,
                "canceled_at": _s(t.canceled_at),
                "settlements": [{"amount": _s(s.amount), "date": _s(s.date), "account": s.account.name if s.account else None,
                                 "payment_method": s.payment_method, "notes": s.notes, "reversed_at": _s(s.reversed_at)}
                                for s in t.settlements.select_related("account")],
                "changes": [{"field": c.field, "old": c.old, "new": c.new, "note": c.note, "at": _s(c.created_at)} for c in t.changes.all()],
                "attachments": []}
        for a in t.attachments.all():
            entry = {"name": a.name, "content_type": a.content_type}
            if with_files:
                try:
                    with a.file.open("rb") as fh:
                        entry["data"] = base64.b64encode(fh.read()).decode()
                except FileNotFoundError:
                    entry["missing"] = True
            item["attachments"].append(entry)
        data["transactions"].append(item)
    for b in project.finance_budgets.filter(owner=user).select_related("category", "epic", "milestone"):
        data["budgets"].append({"name": b.name, "amount": _s(b.amount), "currency": b.currency, "start_date": _s(b.start_date),
                                "end_date": _s(b.end_date), "category": b.category.name if b.category else None, "epic": b.epic.number if b.epic else None,
                                "milestone": b.milestone.name if b.milestone else None, "alert_levels": b.alert_levels, "status": b.status,
                                "block_on_exceed": b.block_on_exceed, "work_project": b.work_project and b.work_project.name})
    return data


@transaction.atomic
def restore_project(user, project, data):
    """Restaura num projeto do próprio usuário. Idempotente por `uid`; valida vínculos ao final."""
    if not isinstance(data, dict) or data.get("neo_finance_backup") != VERSION:
        raise ValidationError("Arquivo de backup financeiro inválido ou de versão não suportada.")
    from django.utils.dateparse import parse_date, parse_datetime
    dt = lambda v: parse_datetime(v) if v else None  # noqa: E731
    cats = {}
    for c in data.get("categories", []):
        obj, _ = FinancialCategory.objects.get_or_create(project=project, name=c["name"], defaults={
            "owner": user, "description": c["description"], "kind": c["kind"], "color": c["color"], "icon": c["icon"], "active": c["active"]})
        cats[c["name"]] = obj
    for c in data.get("categories", []):
        if c.get("parent") and c["parent"] in cats and not cats[c["name"]].parent_id:
            cats[c["name"]].parent = cats[c["parent"]]
            cats[c["name"]].save(update_fields=["parent"])
    accts = {}
    for a in data.get("accounts", []):
        obj, _ = FinancialAccount.objects.get_or_create(owner=user, name=a["name"], defaults={
            "kind": a["kind"], "currency": a["currency"], "institution": a["institution"], "active": a["active"],
            "opening_balance": svc.D(a["opening_balance"])})
        obj.projects.add(project) if obj.projects.exists() else None
        accts[a["name"]] = obj
    wps = {w.name: w for w in project.work_projects.filter(owner=user)}
    epics = {e.number: e for e in Epic.objects.filter(project=project, owner=user)}
    miles = {m.name: m for m in Milestone.objects.filter(project=project, owner=user)}
    recs, insts = {}, {}
    for r in data.get("recurrences", []):
        recs[r["key"]] = FinancialRecurrence.objects.create(
            owner=user, project=project, work_project=wps.get(r.get("work_project")), kind=r["kind"], title=r["title"], amount=svc.D(r["amount"]), currency=r["currency"],
            category=cats.get(r["category"]), account=accts.get(r["account"]), counterparty=r["counterparty"], frequency=r["frequency"],
            interval_days=r["interval_days"], start_date=parse_date(r["start_date"]), end_date=parse_date(r["end_date"]) if r["end_date"] else None,
            occurrences=r["occurrences"], due_day=r["due_day"], is_subscription=r["is_subscription"], active=False)  # sem regerar ocorrências
    for i in data.get("installments", []):
        insts[i["key"]] = FinancialInstallment.objects.create(
            owner=user, project=project, work_project=wps.get(i.get("work_project")), kind=i["kind"], title=i["title"], total_amount=svc.D(i["total_amount"]), count=i["count"],
            currency=i["currency"], first_due=parse_date(i["first_due"]), frequency=i["frequency"], interval_days=i["interval_days"])
    by_uid, created, skipped = {}, 0, 0
    pending_refunds = []
    from apps.core.models import Tag
    for t in data.get("transactions", []):
        if Tx.objects.filter(uid=t["uid"]).exists():
            skipped += 1
            continue
        tx = Tx(owner=user, project=project, work_project=wps.get(t.get("work_project")), uid=t["uid"], kind=t["kind"], title=t["title"], description=t["description"],
                planned_amount=svc.D(t["planned_amount"]), currency=t["currency"], category=cats.get(t["category"]),
                competence_date=parse_date(t["competence_date"]), due_date=parse_date(t["due_date"]) if t["due_date"] else None,
                status=t["status"], payment_method=t["payment_method"], account=accts.get(t["account"]), to_account=accts.get(t["to_account"]),
                counterparty=t["counterparty"], epic=epics.get(t["epic"]), milestone=miles.get(t["milestone"]), notes=t["notes"],
                recurrence=recs.get(t["recurrence"]), installment=insts.get(t["installment"]), sequence=t["sequence"],
                external_id=t["external_id"], canceled_at=dt(t["canceled_at"]))
        tx.save()
        by_uid[t["uid"]] = tx
        if t["refund_of"]:
            pending_refunds.append((tx, t["refund_of"]))
        tx.tags.set([Tag.objects.get_or_create(owner=user, name=n)[0] for n in t["tags"]])
        for s in t["settlements"]:
            FinancialSettlement.objects.create(owner=user, transaction=tx, amount=svc.D(s["amount"]), date=parse_date(s["date"]),
                                               account=accts.get(s["account"]), payment_method=s["payment_method"], notes=s["notes"],
                                               reversed_at=dt(s["reversed_at"]))
        for c in t["changes"]:
            FinancialChange.objects.create(owner=user, transaction=tx, field=c["field"], old=c["old"], new=c["new"], note=c["note"])
        for a in t["attachments"]:
            if a.get("data"):
                att = FinancialAttachment(owner=user, transaction=tx, name=a["name"], content_type=a["content_type"], size=0)
                raw = base64.b64decode(a["data"])
                att.size = len(raw)
                att.file.save(a["name"], ContentFile(raw), save=False)
                att.save()
        created += 1
    for tx, uid in pending_refunds:
        tx.refund_of = by_uid.get(uid) or Tx.objects.filter(uid=uid, owner=user).first()
        tx.save(update_fields=["refund_of"])
    for b in data.get("budgets", []):
        FinancialBudget.objects.get_or_create(project=project, owner=user, name=b["name"], start_date=parse_date(b["start_date"]), defaults={
            "amount": svc.D(b["amount"]), "currency": b["currency"], "end_date": parse_date(b["end_date"]), "category": cats.get(b["category"]),
            "epic": epics.get(b["epic"]), "milestone": miles.get(b["milestone"]), "alert_levels": b["alert_levels"], "status": b["status"],
            "block_on_exceed": b["block_on_exceed"], "work_project": wps.get(b.get("work_project"))})
    problems = validate(user, project)
    if problems:
        raise ValidationError(problems)
    return {"created": created, "skipped": skipped}


def validate(user, project):
    """Confere relações e totais após restaurar (ou a qualquer momento)."""
    problems = []
    for t in Tx.objects.filter(owner=user, project=project).select_related("category", "account", "epic", "milestone", "task"):
        if t.category and t.category.project_id != project.pk:
            problems.append(f"{t.title}: categoria de outro projeto")
        if t.epic and t.epic.project_id != project.pk:
            problems.append(f"{t.title}: épico de outro projeto")
        if t.account and t.account.owner_id != user.pk:
            problems.append(f"{t.title}: conta de outro usuário")
        total = sum((s.amount for s in t.settlements.filter(reversed_at__isnull=True)), svc.ZERO)
        if total != t.settled_amount and t.status != "canceled":
            svc.refresh_status(t)
        if total > t.planned_amount:
            problems.append(f"{t.title}: liquidações acima do valor previsto")
    return problems
