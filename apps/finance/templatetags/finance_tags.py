from decimal import Decimal

from django import template

from apps.finance.models import SYMBOLS

register = template.Library()


def brl(value, currency="BRL"):
    """1234.5 -> 'R$ 1.234,50' (pt-BR). Aceita Decimal/int/str; None vira '—'."""
    if value is None or value == "":
        return "—"
    v = Decimal(str(value)).quantize(Decimal("0.01"))
    sign = "-" if v < 0 else ""
    inte, frac = f"{abs(v):.2f}".split(".")
    inte = f"{int(inte):,}".replace(",", ".")
    return f"{sign}{SYMBOLS.get(currency, currency)} {inte},{frac}"


@register.filter(name="money")
def money(value, currency="BRL"):
    return brl(value, currency)


@register.simple_tag
def money_hidden(value, currency="BRL", hide=False):
    return f"{SYMBOLS.get(currency, currency)} ••••" if hide else brl(value, currency)


@register.filter
def tone(value):
    """Cor semântica de um valor: positivo verde, negativo vermelho."""
    try:
        v = Decimal(str(value))
    except Exception:
        return ""
    return "text-success" if v > 0 else "text-danger" if v < 0 else ""


@register.filter
def pct_int(value):
    try:
        return int(Decimal(str(value)))
    except Exception:
        return 0
