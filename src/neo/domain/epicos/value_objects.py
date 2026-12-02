"""Value objects e regras de validação do agregado Épico."""

from __future__ import annotations

from datetime import date
from enum import Enum

from neo.domain.epicos.errors import DadosEpicoInvalidosError


class StatusEpico(str, Enum):
    """Status possíveis de um Épico no ciclo de vida de projeto."""

    PLANEJAMENTO = "planejamento"
    EM_ANDAMENTO = "em_andamento"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"

    @classmethod
    def de_string(cls, valor: str) -> StatusEpico:
        try:
            return cls(valor.strip().lower())
        except (ValueError, AttributeError) as exc:
            raise DadosEpicoInvalidosError(
                f"Status de épico inválido: '{valor}'. Valores permitidos: "
                f"{', '.join(e.value for e in cls)}.",
                campo="status",
            ) from exc


def validar_titulo_epico(titulo: str | None) -> str:
    """Valida o título do épico (1 a 150 caracteres)."""
    if titulo is None:
        raise DadosEpicoInvalidosError("O título do épico é obrigatório.", campo="titulo")
    limpo = titulo.strip()
    if not limpo:
        raise DadosEpicoInvalidosError(
            "O título do épico não pode ser vazio ou conter apenas espaços.",
            campo="titulo",
        )
    if len(limpo) > 150:
        raise DadosEpicoInvalidosError(
            f"O título do épico deve ter no máximo 150 caracteres (recebido {len(limpo)}).",
            campo="titulo",
        )
    return limpo


def validar_descricao_epico(descricao: str | None) -> str | None:
    """Valida a descrição do épico (opcional, até 5000 caracteres)."""
    if descricao is None:
        return None
    limpo = descricao.strip()
    if not limpo:
        return None
    if len(limpo) > 5000:
        raise DadosEpicoInvalidosError(
            f"A descrição do épico deve ter no máximo 5000 caracteres (recebido {len(limpo)}).",
            campo="descricao",
        )
    return limpo


def validar_periodo_epico(data_inicio: date | None, data_alvo: date | None) -> None:
    """Garante que a data alvo não seja anterior à data de início."""
    if data_inicio is not None and data_alvo is not None and data_alvo < data_inicio:
        raise DadosEpicoInvalidosError(
            "A data alvo do épico não pode ser anterior à data de início.",
            campo="data_alvo",
        )
