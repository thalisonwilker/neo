"""Exportação de relatórios: CSV, XLSX e PDF (sem dependências externas)."""
import csv
import io
import zipfile
from datetime import date
from decimal import Decimal
from xml.sax.saxutils import escape

from .templatetags.finance_tags import brl


def _text(v):
    s = "" if v is None else (f"{v:%d/%m/%Y}" if isinstance(v, date) else str(v))
    return "'" + s if s[:1] in ("=", "+", "-", "@") and not isinstance(v, (int, Decimal)) else s  # evita injeção de fórmula


def _cell(v, kind, cur):
    if isinstance(v, Decimal):
        return brl(v, cur) if kind == "money" else (f"{v}%" if kind == "pct" else str(v))
    return _text(v)


def to_csv(report):
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow([report["title"]])
    w.writerow([report["disclaimer"]])
    w.writerow([c[0] for c in report["columns"]])
    for r in report["rows"] + ([report["totals"]] if report["totals"] else []):
        w.writerow([(str(v).replace(".", ",") if isinstance(v, Decimal) else _text(v)) for v in r])
    return ("﻿" + out.getvalue()).encode("utf-8")


def _col(i):
    return chr(65 + i)


def to_xlsx(report):
    rows = [[report["title"]], [report["disclaimer"]], [c[0] for c in report["columns"]]] + report["rows"] + ([report["totals"]] if report["totals"] else [])
    sheet = []
    for ri, r in enumerate(rows, 1):
        cells = []
        for ci, v in enumerate(r):
            ref = f"{_col(ci)}{ri}"
            if isinstance(v, Decimal):
                cells.append(f'<c r="{ref}"><v>{v}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(_text(v))}</t></is></c>')
        sheet.append(f'<row r="{ri}">{"".join(cells)}</row>')
    files = {
        "[Content_Types].xml": '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        "_rels/.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        "xl/workbook.xml": '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Relatório" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        "xl/worksheets/sheet1.xml": '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(sheet) + "</sheetData></worksheet>",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def _pdf_str(s):
    return s.encode("cp1252", "replace").decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def to_pdf(report):
    """PDF simples (Courier 8pt, A4 retrato) com paginação — legível e sem dependências."""
    cols = report["columns"]
    table = [[c[0] for c in cols]] + [[_cell(v, cols[i][1], report["currency"]) for i, v in enumerate(r)]
                                      for r in report["rows"] + ([report["totals"]] if report["totals"] else [])]
    widths = [min(28, max(len(r[i]) for r in table)) for i in range(len(cols))]
    lines = []
    for ri, r in enumerate(table):
        lines.append(" ".join((c[:w].rjust(w) if cols[i][1] in ("money", "pct") else c[:w].ljust(w)) for i, (c, w) in enumerate(zip(r, widths))))
        if ri == 0:
            lines.append("-" * min(len(lines[0]), 110))
    head = [report["title"], report["disclaimer"][:105], f"Projetos: {', '.join(report['projects'])}"[:105], ""]
    per_page = 70
    body = head + lines
    pages = [body[i:i + per_page] for i in range(0, len(body), per_page)] or [[]]
    objs = []
    objs.append("<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>")
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")
    for i, pg in enumerate(pages):
        stream = "BT /F1 8 Tf 10 TL 40 800 Td " + " T* ".join(f"({_pdf_str(l)}) Tj" for l in pg) + " ET"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>")
        objs.append(f"<< /Length {len(stream.encode('latin-1', 'replace'))} >>\nstream\n{stream}\nendstream")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for n, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{n} 0 obj\n".encode() + o.encode("latin-1", "replace") + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)


FORMATS = {"csv": (to_csv, "text/csv; charset=utf-8"), "xlsx": (to_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
           "pdf": (to_pdf, "application/pdf")}
