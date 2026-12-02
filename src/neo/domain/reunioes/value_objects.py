"""Value objects e validações do agregado Reunião."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from urllib.parse import urlparse

from neo.domain.reunioes.errors import DadosReuniaoInvalidosError


class StatusReuniao(str, Enum):
    """Status possíveis de uma Reunião."""

    AGENDADA = "agendada"
    REALIZADA = "realizada"
    CANCELADA = "cancelada"

    @classmethod
    def de_string(cls, valor: str) -> StatusReuniao:
        try:
            return cls(valor.strip().lower())
        except (ValueError, AttributeError) as exc:
            raise DadosReuniaoInvalidosError(
                f"Status de reunião inválido: '{valor}'. Valores permitidos: "
                f"{', '.join(e.value for e in cls)}.",
                campo="status",
            ) from exc


def validar_titulo_reuniao(titulo: str | None) -> str:
    """Valida o título da reunião (1 a 150 caracteres)."""
    if titulo is None:
        raise DadosReuniaoInvalidosError("O título da reunião é obrigatório.", campo="titulo")
    limpo = titulo.strip()
    if not limpo:
        raise DadosReuniaoInvalidosError(
            "O título da reunião não pode ser vazio ou conter apenas espaços.",
            campo="titulo",
        )
    if len(limpo) > 150:
        raise DadosReuniaoInvalidosError(
            f"O título da reunião deve ter no máximo 150 caracteres (recebido {len(limpo)}).",
            campo="titulo",
        )
    return limpo


def validar_link_url_reuniao(link_url: str | None) -> str | None:
    """Valida formato de URL do link de videochamada (opcional)."""
    if link_url is None:
        return None
    limpo = link_url.strip()
    if not limpo:
        return None
    parsed = urlparse(limpo)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise DadosReuniaoInvalidosError(
            "O link da videochamada deve ser uma URL válida iniciando com http:// ou https://.",
            campo="link_url",
        )
    return limpo


def validar_pauta_reuniao(pauta: str | None) -> str | None:
    """Valida a pauta/anotações da reunião (opcional, até 5000 caracteres)."""
    if pauta is None:
        return None
    limpo = pauta.strip()
    if not limpo:
        return None
    if len(limpo) > 5000:
        raise DadosReuniaoInvalidosError(
            f"A pauta da reunião deve ter no máximo 5000 caracteres (recebido {len(limpo)}).",
            campo="pauta",
        )
    return limpo


def validar_periodo_reuniao(data_inicio: datetime | None, data_fim: datetime | None) -> None:
    """Garante que a data de término não seja anterior à data de início."""
    if data_inicio is None:
        raise DadosReuniaoInvalidosError(
            "A data/hora de início é obrigatória.", campo="data_inicio"
        )
    if data_fim is not None and data_fim < data_inicio:
        raise DadosReuniaoInvalidosError(
            "A data/hora de término da reunião não pode ser anterior à data de início.",
            campo="data_fim",
        )
