"""Caso de uso ObterPrazosConsolidados."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import UUID

from neo.application.prazos.dtos import PrazosConsolidadosDTO
from neo.application.tarefas.dtos import RespostaTarefa
from neo.domain.tarefas.ports import RepositorioDeTarefas
from neo.domain.tarefas.value_objects import (
    CampoOrdenacaoTarefa,
    CriteriosListagemTarefas,
    DirecaoOrdenacao,
    StatusTarefa,
    hoje_oficial,
)


class ObterPrazosConsolidados:
    """Consolida tarefas com prazo agrupadas por urgência (Atrasadas, Hoje, Semana, 30 dias)."""

    def __init__(self, repositorio_tarefas: RepositorioDeTarefas) -> None:
        self._repositorio = repositorio_tarefas

    async def executar(
        self,
        espaco_id: UUID,
        *,
        projeto_id: UUID | None = None,
        data_referencia: date | None = None,
    ) -> PrazosConsolidadosDTO:
        hoje = data_referencia or hoje_oficial()
        # Domingo da semana atual
        domingo_semana = hoje + timedelta(days=(6 - hoje.weekday()))
        limite_30_dias = hoje + timedelta(days=30)

        # Buscar tarefas com prazo
        criterios = CriteriosListagemTarefas(
            projeto_id=projeto_id,
            apenas_com_prazo=True,
            ordenar_por=CampoOrdenacaoTarefa.PRAZO_FINAL,
            ordem=DirecaoOrdenacao.ASC,
            pagina=1,
            tamanho_pagina=100,
        )
        tarefas, _ = await self._repositorio.listar(espaco_id, criterios)

        atrasadas: list[RespostaTarefa] = []
        vencem_hoje: list[RespostaTarefa] = []
        esta_semana: list[RespostaTarefa] = []
        proximos_30_dias: list[RespostaTarefa] = []

        total_com_prazo = 0

        for t in tarefas:
            if t.prazo_final is None:
                continue

            total_com_prazo += 1
            dto = RespostaTarefa.de_entidade(t, hoje)

            # Atrasadas: prazo < hoje e não concluída / não cancelada
            if t.prazo_final < hoje:
                if t.status not in (StatusTarefa.CONCLUIDA, StatusTarefa.CANCELADA):
                    atrasadas.append(dto)
            elif t.prazo_final == hoje:
                vencem_hoje.append(dto)
            elif hoje < t.prazo_final <= domingo_semana:
                esta_semana.append(dto)
            elif domingo_semana < t.prazo_final <= limite_30_dias:
                proximos_30_dias.append(dto)

        return PrazosConsolidadosDTO(
            atrasadas=atrasadas,
            vencem_hoje=vencem_hoje,
            esta_semana=esta_semana,
            proximos_30_dias=proximos_30_dias,
            total_com_prazo=total_com_prazo,
            total_atrasadas=len(atrasadas),
            total_hoje=len(vencem_hoje),
            total_semana=len(esta_semana),
        )
