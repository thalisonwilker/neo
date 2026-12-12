"""Campos comuns do projeto não guardam segredos (spec 007, FR-014)."""
import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError

SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|ATATT[\w-]{20,}|AKIA[0-9A-Z]{16}"
    r"|sk-[\w-]{20,}|xox[abprs]-[\w-]{10,})"
)
WARNING = "Não informe senhas, chaves, tokens nem conteúdo de .env."


def reject_secrets(value):
    value = str(value)
    url_with_password = any(urlsplit(part).password for part in re.findall(r"[a-z][a-z0-9+.-]*://[^\s/]+@\S*", value, re.I))
    if SECRET.search(value) or url_with_password:
        raise ValidationError(f"Isso parece uma credencial. {WARNING}")
