import markdown as md
import nh3
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

ALLOWED_TAGS = {
    "p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "em", "code", "pre", "blockquote",
    "ul", "ol", "li", "a", "table", "thead", "tbody", "tr", "th", "td", "del",
}


@register.filter
def markdown_safe(text):
    html = md.markdown(text or "", extensions=["extra", "sane_lists", "nl2br"])
    return mark_safe(nh3.clean(html, tags=ALLOWED_TAGS, attributes={"a": {"href"}}, url_schemes={"http", "https", "mailto"}))


@register.filter
def get_item(d, key):
    return d.get(key)


@register.simple_tag(takes_context=True)
def qs_replace(context, **kwargs):
    """Mantém a query string atual substituindo/removendo chaves."""
    q = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            q.pop(k, None)
        else:
            q[k] = v
    return q.urlencode()


@register.inclusion_tag("components/cards/progress.html")
def progress_bar(value, color="blue"):
    return {"value": int(value or 0), "color": color}


PRIORITY_COLORS = {1: "secondary", 2: "azure", 3: "orange", 4: "red"}
STATUS_COLORS = {"todo": "secondary", "doing": "blue", "blocked": "red", "done": "green",
                 "planned": "secondary", "active": "blue", "paused": "yellow", "archived": "dark", "cancelled": "dark", "canceled": "dark",
                 "idea": "cyan"}


@register.filter
def prio_color(v):
    return PRIORITY_COLORS.get(v, "secondary")


@register.filter
def status_color(v):
    return STATUS_COLORS.get(v, "secondary")


# ---------- helpers do redesign ----------
from datetime import date as _date, datetime as _datetime  # noqa: E402

from django.utils import timezone as _tz  # noqa: E402
from django.utils.timesince import timesince as _timesince  # noqa: E402

_MONTHS = ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
PRIORITY_LABELS = {1: "Baixa", 2: "Média", 3: "Alta", 4: "Urgente"}


def _short(d):
    return f"{d.day} {_MONTHS[d.month - 1]}"


@register.filter
def due_label(d):
    """Prazo legível: Hoje, Amanhã, Ontem ou '12 dez.'."""
    if not d:
        return "Sem prazo"
    diff = (d - _tz.localdate()).days
    return {0: "Hoje", 1: "Amanhã", -1: "Ontem"}.get(diff) or _short(d)


@register.filter
def rel_datetime(dt):
    """'Hoje, 10:24' / 'Ontem, 18:30' / '9 dez., 14:10'."""
    if not dt:
        return ""
    dt = _tz.localtime(dt)
    diff = (dt.date() - _tz.localdate()).days
    day = {0: "Hoje", -1: "Ontem"}.get(diff) or _short(dt.date())
    return f"{day}, {dt:%H:%M}"


@register.filter
def ago(dt):
    """'Há 1 hora', 'Agora há pouco'."""
    if not dt:
        return ""
    if (_tz.now() - dt).total_seconds() < 60:
        return "Agora há pouco"
    return "Há " + _timesince(dt, depth=1)


@register.filter
def prio_label(v):
    return PRIORITY_LABELS.get(v, "")


@register.filter
def activity_icon(text):
    """Ícone e tom da atividade, inferidos da descrição registrada."""
    t = (text or "").lower()
    if "concluíd" in t:
        return "circle-check-filled text-success"
    if "meta" in t and "atingid" in t:
        return "trophy text-warning"
    if "anotação" in t:
        return "pencil text-primary"
    if "compromisso" in t or "evento" in t:
        return "calendar-event text-info"
    if "projeto" in t:
        return "refresh text-secondary"
    return "point text-secondary"


@register.filter
def hex_rgb(color):
    """'#3B82F6' -> '59,130,246' (para rgba() em CSS inline)."""
    c = (color or "#3B82F6").lstrip("#")
    if len(c) != 6:
        c = "3B82F6"
    try:
        return ",".join(str(int(c[i:i + 2], 16)) for i in (0, 2, 4))
    except ValueError:
        return "59,130,246"
