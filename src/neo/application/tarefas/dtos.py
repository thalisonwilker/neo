"""DTOs da camada de aplicacao para o modulo de Tarefas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from neo.domain.tarefas.entities import Tarefa
from neo.domain.tarefas.value_objects import (
    IndicadoresTarefas,
    PrioridadeTarefa,
    StatusTarefa,
)


@dataclass(frozen=True)
class EntradaCriarTarefa:
    """Dados de entrada para criacao de Tarefa."""

    espaco_id: UUID
    projeto_id: UUID | None
    titulo: str
    descricao: str | None = None
    prioridade: str = PrioridadeTarefa.NORMAL.value
    status: str = StatusTarefa.PENDENTE.value
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: Decimal | int | float | str | None = None
    epico_id: UUID | None = None
    chave_idempotencia: str | None = None


@dataclass(frozen=True)
class EntradaEditarTarefa:
    """Dados de entrada para edicao cadastral de Tarefa."""

    espaco_id: UUID
    tarefa_id: UUID
    titulo: str
    descricao: str | None = None
    prioridade: str = PrioridadeTarefa.NORMAL.value
    status: str = StatusTarefa.PENDENTE.value
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: Decimal | int | float | str | None = None
    epico_id: UUID | None = None


@dataclass(frozen=True)
class EntradaAlterarStatusTarefa:
    """Dados de entrada para alteracao inline de status."""

    espaco_id: UUID
    tarefa_id: UUID
    status: str


@dataclass(frozen=True)
class EntradaTransferirTarefa:
    """Dados de entrada para transferencia de projeto."""

    espaco_id: UUID
    tarefa_id: UUID
    novo_projeto_id: UUID


@dataclass(frozen=True)
class EntradaListarTarefas:
    """Parametros para listagem de tarefas."""

    espaco_id: UUID
    projeto_id: UUID | None = None
    epico_id: UUID | None = None
    apenas_com_prazo: bool = False
    busca: str | None = None
    status: str | None = None
    prioridade: str | None = None
    ordenar_por: str | None = None
    ordem: str | None = None
    pagina: int = 1
    tamanho_pagina: int = 20


@dataclass(frozen=True)
class RespostaTarefa:
    """Representacao estruturada da Tarefa para resposta."""

    id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    titulo: str
    descricao: str | None
    status: str
    prioridade: str
    data_inicio: date | None
    prazo_final: date | None
    estimativa_horas: Decimal | None
    concluido_em: datetime | None
    criado_em: datetime
    atualizado_em: datetime
    atrasada: bool
    nome_projeto: str | None = None
    epico_id: UUID | None = None
    nome_epico: str | None = None

    @classmethod
    def de_entidade(cls, tarefa: Tarefa, data_referencia: date | None = None) -> RespostaTarefa:
        """Converte a entidade de dominio para o DTO de resposta."""
        return cls(
            id=tarefa.id,
            projeto_id=tarefa.projeto_id,
            criado_por_usuario_id=tarefa.criado_por_usuario_id,
            titulo=tarefa.titulo,
            descricao=tarefa.descricao,
            status=tarefa.status.value,
            prioridade=tarefa.prioridade.value,
            data_inicio=tarefa.data_inicio,
            prazo_final=tarefa.prazo_final,
            estimativa_horas=tarefa.estimativa_horas,
            concluido_em=tarefa.concluido_em,
            criado_em=tarefa.criado_em,
            atualizado_em=tarefa.atualizado_em,
            atrasada=tarefa.esta_atrasada(data_referencia),
            nome_projeto=tarefa.nome_projeto,
            epico_id=tarefa.epico_id,
            nome_epico=tarefa.nome_epico,
        )


@dataclass(frozen=True)
class RespostaListaTarefas:
    """Resposta paginada contendo itens, paginacao e indicadores."""

    itens: list[RespostaTarefa]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
    indicadores: IndicadoresTarefas
