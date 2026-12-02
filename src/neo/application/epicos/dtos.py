"""DTOs para casos de uso do agregado Épico."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from neo.domain.epicos import Epico, StatusEpico


@dataclass(frozen=True)
class CriarEpicoDTO:
    projeto_id: UUID
    titulo: str
    descricao: str | None = None
    status: StatusEpico = StatusEpico.PLANEJAMENTO
    data_inicio: date | None = None
    data_alvo: date | None = None


@dataclass(frozen=True)
class EditarEpicoDTO:
    titulo: str | None = None
    descricao: str | None = None
    status: StatusEpico | None = None
    data_inicio: date | None = None
    data_alvo: date | None = None


@dataclass(frozen=True)
class EpicoDTO:
    id: UUID
    projeto_id: UUID
    titulo: str
    descricao: str | None
    status: str
    data_inicio: date | None
    data_alvo: date | None
    percentual_conclusao: float
    total_tarefas: int
    tarefas_concluidas: int
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None

    @classmethod
    def de_dominio(cls, epico: Epico) -> EpicoDTO:
        return cls(
            id=epico.id,
            projeto_id=epico.projeto_id,
            titulo=epico.titulo,
            descricao=epico.descricao,
            status=epico.status.value,
            data_inicio=epico.data_inicio,
            data_alvo=epico.data_alvo,
            percentual_conclusao=epico.percentual_conclusao,
            total_tarefas=epico.total_tarefas,
            tarefas_concluidas=epico.tarefas_concluidas,
            criado_em=epico.criado_em,
            atualizado_em=epico.atualizado_em,
            nome_projeto=epico.nome_projeto,
        )
