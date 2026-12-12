"""Linha do tempo no formato Gantt (spec 007, FR-021 a FR-026).

Função pura: recebe itens já calculados (datas, progresso, estado) e devolve cabeçalho, linhas e posições
em porcentagem. Nenhum prazo é inventado: barra só com início e término; evolução contínua fica aberta;
data única vira ponto; sem data, só texto.
"""
from datetime import date, timedelta

from django.utils import timezone

# zoom: (rótulo, mínimo de períodos, máximo de períodos)
ZOOMS = {"week": ("Semanas", 12, 52), "month": ("Meses", 6, 36), "quarter": ("Trimestres", 4, 20)}
MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MIN_WIDTH = 1.2


def item(kind, name, *, url="#", code="", start=None, end=None, ongoing=False, pct=None, done=False,
         late=False, status="", depends=()):
    return {"kind": kind, "name": name, "url": url, "code": code, "start": start, "end": None if ongoing else end,
            "ongoing": ongoing, "pct": pct, "done": done, "late": late, "status": status, "depends": list(depends)}


def _period_start(d, zoom):
    if zoom == "week":
        return d - timedelta(days=d.weekday())
    if zoom == "month":
        return d.replace(day=1)
    return date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)


def _shift(d, zoom, n=1):
    if zoom == "week":
        return d + timedelta(days=7 * n)
    m = d.month - 1 + n * (1 if zoom == "month" else 3)
    return date(d.year + m // 12, m % 12 + 1, 1)


def _label(d, zoom):
    if zoom == "week":
        return f"{d.day}/{d.month:02d}"
    if zoom == "month":
        return f"{MONTHS[d.month - 1]}/{str(d.year)[2:]}"
    return f"T{(d.month - 1) // 3 + 1}/{str(d.year)[2:]}"


def _window(dates, zoom, today):
    """Períodos que cobrem todas as datas e hoje, dentro dos limites do zoom."""
    _, minimum, maximum = ZOOMS[zoom]
    lo, hi = min([today, *dates]), max([today, *dates])
    start = _period_start(lo, zoom)
    if _shift(start, zoom, maximum) <= hi:  # não cabe tudo: preserva um terço da janela para o passado
        start = max(start, _shift(_period_start(today, zoom), zoom, -(maximum // 3)))
    ticks = [start]
    while len(ticks) < maximum and (len(ticks) < minimum or _shift(ticks[-1], zoom) <= hi):
        ticks.append(_shift(ticks[-1], zoom))
    return ticks, _shift(ticks[-1], zoom)


def _fmt(d):
    return d.strftime("%d/%m/%Y")


def _dates_text(it):
    start, end = it["start"], it["end"]
    if it["ongoing"]:
        return f"Evolução contínua desde {_fmt(start)}" if start else "Evolução contínua · sem data de início"
    if it["kind"] == "milestone":
        return f"Data prevista {_fmt(end)}" if end else "Sem datas definidas"
    if start and end:
        return f"{_fmt(start)} a {_fmt(end)}"
    if start:
        return f"Início {_fmt(start)} · sem prazo"
    if end:
        return f"Prazo {_fmt(end)} · sem início"
    return "Sem datas definidas"


def _summary(it):
    if it["kind"] == "milestone":
        return "Marco · " + ("Alcançado" if it["done"] else "Atrasado" if it["late"] else "Pendente")
    parts = ["sem tarefas" if it["pct"] is None else f"{it['pct']}% concluído"]
    if it["late"]:
        parts.append("Atrasado")
    elif it["status"]:
        parts.append(it["status"])
    if it["ongoing"]:
        parts.append("Evolução contínua")
    return " · ".join(parts)


def _place(it, start, end, pos):
    """Forma e posição do item: bar (início e término), open (contínuo), point (uma data), none, outside."""
    first, last = it["start"], it["end"]
    if it["ongoing"]:
        if not first:
            return {"shape": "none"}
        if first >= end:
            return {"shape": "outside"}
        return {"shape": "open", "left": pos(first), "width": 100 - pos(first), "clip_left": first < start}
    if first and last and last >= first:
        if last < start or first >= end:
            return {"shape": "outside"}
        left, right = pos(first), pos(last + timedelta(days=1))
        width = max(right - left, MIN_WIDTH)
        return {"shape": "bar", "left": min(left, 100 - width), "width": width,
                "clip_left": first < start, "clip_right": last >= end}
    single = last or first
    if not single:
        return {"shape": "none"}
    if not start <= single < end:
        return {"shape": "outside"}
    return {"shape": "point", "left": pos(single)}


def build(items, zoom="month", today=None):
    today = today or timezone.localdate()
    zoom = zoom if zoom in ZOOMS else "month"
    dates = [d for it in items for d in (it["start"], it["end"]) if d]
    ticks, end = _window(dates, zoom, today)
    start = ticks[0]
    span = (end - start).days

    def pos(d):
        return max(0.0, min(100.0, (d - start).days * 100 / span))

    header = [{"label": _label(t, zoom), "left": pos(t), "width": pos(_shift(t, zoom)) - pos(t)} for t in ticks]
    rows = []
    for it in sorted(items, key=lambda i: (i["start"] or i["end"] or date.max, i["name"].lower())):
        rows.append({**it, **_place(it, start, end, pos), "summary": _summary(it), "dates_text": _dates_text(it)})
    return {"zoom": zoom, "header": header, "cols": len(ticks), "rows": rows, "start": start, "end": end,
            "today_left": pos(today) if start <= today < end else None, "today": today}
