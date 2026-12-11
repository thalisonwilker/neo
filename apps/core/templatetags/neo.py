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


@register.inclusion_tag("components/progress.html")
def progress_bar(value, color="blue"):
    return {"value": int(value or 0), "color": color}


PRIORITY_COLORS = {1: "secondary", 2: "azure", 3: "orange", 4: "red"}
STATUS_COLORS = {"todo": "secondary", "doing": "blue", "blocked": "red", "done": "green",
                 "planned": "secondary", "active": "blue", "paused": "yellow", "archived": "dark", "cancelled": "dark"}


@register.filter
def prio_color(v):
    return PRIORITY_COLORS.get(v, "secondary")


@register.filter
def status_color(v):
    return STATUS_COLORS.get(v, "secondary")
