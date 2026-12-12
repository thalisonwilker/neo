"""Importação de movimentações. CSV completo; OFX como parser plugável (base para integrações futuras)."""
import csv
import io
import re
from datetime import datetime

from django.core.exceptions import ValidationError
from django.db import transaction

from . import services as svc
from .models import FinancialCategory, FinancialTransaction as Tx, Kind, Status

MAX_BYTES = 2 * 1024 * 1024
FIELDS = [("title", "Título/descrição", True), ("amount", "Valor", True), ("date", "Data (vencimento)", True),
          ("kind", "Tipo (receita/despesa)", False), ("category", "Categoria", False), ("counterparty", "Favorecido/pagador", False),
          ("status", "Situação (pago/recebido…)", False), ("external_id", "Identificador externo", False)]
ALIASES = {"title": ("titulo", "descricao", "historico", "memo", "name", "description"), "amount": ("valor", "amount", "total"),
           "date": ("data", "vencimento", "date", "dt"), "kind": ("tipo", "type"), "category": ("categoria", "category"),
           "counterparty": ("favorecido", "pagador", "contraparte", "payee"), "status": ("situacao", "status"),
           "external_id": ("id", "fitid", "identificador")}
SETTLED_WORDS = {"pago", "paga", "recebido", "recebida", "liquidado", "liquidada", "paid", "settled", "sim"}


def decode(raw: bytes):
    if len(raw) > MAX_BYTES:
        raise ValidationError("Arquivo acima de 2 MB.")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValidationError("Não foi possível ler o arquivo (codificação).")


def parse_csv(text):
    sample = text[:2048]
    delim = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    rows = [r for r in reader if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise ValidationError("O CSV precisa de um cabeçalho e ao menos uma linha.")
    return [h.strip() for h in rows[0]], rows[1:]


def parse_ofx(text):
    """OFX → (cabeçalhos, linhas) no mesmo formato do CSV. Ponto de extensão para integrações bancárias."""
    out = []
    for blk in re.findall(r"<STMTTRN>(.*?)(?:</STMTTRN>|(?=<STMTTRN>)|$)", text, re.S | re.I):
        def tag(name):
            m = re.search(rf"<{name}>([^<\r\n]*)", blk, re.I)
            return m.group(1).strip() if m else ""
        d = tag("DTPOSTED")[:8]
        out.append([f"{d[6:8]}/{d[4:6]}/{d[:4]}" if len(d) == 8 else "", tag("TRNAMT"), tag("NAME") or tag("MEMO"), tag("FITID")])
    if not out:
        raise ValidationError("Nenhuma transação encontrada no OFX.")
    return ["data", "valor", "descricao", "id"], out


def guess_mapping(headers):
    norm = [re.sub(r"[^a-z]", "", __import__("unicodedata").normalize("NFKD", h.lower()).encode("ascii", "ignore").decode()) for h in headers]
    mapping = {}
    for field, names in ALIASES.items():
        for i, n in enumerate(norm):
            if n in names and i not in mapping.values():
                mapping[field] = i
                break
    return mapping


def parse_date(s):
    s = (s or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"data inválida “{s}”")


def preview(user, project, headers, rows, mapping, default_kind=Kind.EXPENSE):
    """Valida cada linha; marca erros e possíveis duplicidades (mesmo tipo, valor, data e título já existentes)."""
    cats = {c.name.lower(): c for c in FinancialCategory.objects.filter(project=project, owner=user)}
    existing = {(t.kind, t.planned_amount, t.due_date or t.competence_date, t.title.strip().lower()): t.pk
                for t in Tx.objects.filter(project=project, owner=user).exclude(status=Status.CANCELED)}
    ext_ids = set(Tx.objects.filter(project=project, owner=user).exclude(external_id="").values_list("external_id", flat=True))
    out, seen = [], set()
    for n, r in enumerate(rows, start=2):
        get = lambda f: (r[mapping[f]].strip() if f in mapping and mapping[f] < len(r) else "")  # noqa: E731
        item = {"line": n, "errors": [], "duplicate": False}
        try:
            amount = svc.D(get("amount"))
            kind = default_kind
            kraw = get("kind").lower()
            if kraw.startswith(("rec", "ent", "inc", "cr")):
                kind = Kind.INCOME
            elif kraw.startswith(("des", "sa", "exp", "deb")):
                kind = Kind.EXPENSE
            elif "kind" not in mapping:
                kind = Kind.INCOME if amount > 0 and default_kind == "auto" else (Kind.EXPENSE if default_kind == "auto" else default_kind)
            if amount == 0:
                raise ValueError("valor zerado")
            amount = abs(amount)
            day = parse_date(get("date"))
            title = get("title")[:160]
            if not title:
                raise ValueError("título vazio")
            item.update(kind=kind, amount=amount, date=day, title=title, counterparty=get("counterparty")[:120],
                        settled=get("status").lower() in SETTLED_WORDS, external_id=get("external_id")[:80])
            cname = get("category")
            item["category"] = cats[cname.lower()].pk if cname and cname.lower() in cats else None
            if cname and cname.lower() not in cats:
                item["errors"].append(f"categoria “{cname}” não existe (ficará sem categoria)")
                item["warning_only"] = True
            key = (kind, amount, day, title.lower())
            item["duplicate"] = key in existing or key in seen or (bool(item["external_id"]) and item["external_id"] in ext_ids)
            seen.add(key)
        except (ValueError, ValidationError) as exc:
            item["errors"].append(str(exc.messages[0] if isinstance(exc, ValidationError) else exc))
        item["fatal"] = bool(item["errors"]) and not item.get("warning_only")
        out.append(item)
    return out


@transaction.atomic
def commit(user, project, items, include_duplicates=False, work_project=None):
    created = skipped = 0
    for it in items:
        if it["fatal"] or (it["duplicate"] and not include_duplicates):
            skipped += 1
            continue
        tx = Tx(owner=user, project=project, work_project=work_project, kind=it["kind"], title=it["title"], planned_amount=it["amount"], currency=project.finance_currency,
                category_id=it["category"], competence_date=it["date"], due_date=it["date"], counterparty=it["counterparty"],
                status=Status.PENDING, external_id=it["external_id"])
        svc.save_transaction(tx, user)
        if it["settled"]:
            svc.settle(tx, user, tx.planned_amount, min(it["date"], __import__("django.utils.timezone", fromlist=["x"]).localdate()))
        created += 1
    return created, skipped
