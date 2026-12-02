"""DTOs para casos de uso do agregado Reunião."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from neo.domain.reunioes import Reuniao, StatusReuniao


@dataclass(frozen=True)
class CriarReuniaoDTO:
    titulo: str
    data_inicio: datetime
    data_fim: datetime | None = None
    projeto_id: UUID | None = None
    link_url: str | None = None
    pauta: str | None = None
    status: StatusReuniao = StatusReuniao.AGENDADA


@dataclass(frozen=True)
class EditarReuniaoDTO:
    titulo: str | None = None
    projeto_id: UUID | None = None
    data_inicio: datetime | None = None
    data_fim: datetime | None = None
    link_url: str | None = None
    pauta: str | None = None
    status: StatusReuniao | None = None


@dataclass(frozen=True)
class ReuniaoDTO:
    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    titulo: str
    data_inicio: datetime
    data_fim: datetime
    link_url: str | None
    pauta: str | None
    status: str
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None

    @classmethod
    def de_dominio(cls, reuniao: Reuniao) -> ReuniaoDTO:
        return cls(
            id=reuniao.id,
            espaco_id=reuniao.espaco_id,
            projeto_id=reuniao.projeto_id,
            criado_por_usuario_id=reuniao.criado_por_usuario_id,
            titulo=reuniao.titulo,
            data_inicio=reuniao.data_inicio,
            data_fim=reuniao.data_fim,
            link_url=reuniao.link_url,
            pauta=reuniao.pauta,
            status=reuniao.status.value,
            criado_em=reuniao.criado_em,
            atualizado_em=reuniao.atualizado_em,
            nome_projeto=reuniao.nome_projeto,
        )
