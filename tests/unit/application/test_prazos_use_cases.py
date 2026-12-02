"""Testes unitários da visão consolidada de Prazos."""

from datetime import date, timedelta
from uuid import UUID, uuid4

import pytest

from neo.application.prazos import ObterPrazosConsolidados
from neo.domain.tarefas.entities import Tarefa
from neo.domain.tarefas.value_objects import (
    CriteriosListagemTarefas,
    PrioridadeTarefa,
    StatusTarefa,
)


class FakeRepositorioTarefasParaPrazos:
    def __init__(self, tarefas: list[Tarefa]):
        self.tarefas = tarefas

    async def listar(self, espaco_id: UUID, criterios: CriteriosListagemTarefas):
        res = [t for t in self.tarefas if t.prazo_final is not None]
        if criterios.projeto_id:
            res = [t for t in res if t.projeto_id == criterios.projeto_id]
        return res, len(res)

    async def obter_indicadores(self, *args, **kwargs):
        raise NotImplementedError()

    async def obter_por_id(self, *args, **kwargs):
        raise NotImplementedError()

    async def obter_por_idempotencia(self, *args, **kwargs):
        raise NotImplementedError()

    async def salvar(self, *args, **kwargs):
        raise NotImplementedError()

    async def excluir(self, *args, **kwargs):
        raise NotImplementedError()


@pytest.mark.asyncio
async def test_obter_prazos_consolidados_agrupamentos():
    espaco_id = uuid4()
    projeto_id = uuid4()
    usuario_id = uuid4()

    hoje = date(2026, 12, 1)  # Terça-feira (weekday=1), domingo=2026-12-06

    t_atrasada = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=projeto_id,
        criado_por_usuario_id=usuario_id,
        titulo="Tarefa Atrasada",
        status=StatusTarefa.PENDENTE,
        prioridade=PrioridadeTarefa.ALTA,
        prazo_final=hoje - timedelta(days=2),
    )
    t_hoje = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=projeto_id,
        criado_por_usuario_id=usuario_id,
        titulo="Tarefa Vence Hoje",
        status=StatusTarefa.EM_ANDAMENTO,
        prioridade=PrioridadeTarefa.NORMAL,
        prazo_final=hoje,
    )
    t_semana = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=projeto_id,
        criado_por_usuario_id=usuario_id,
        titulo="Tarefa Esta Semana",
        status=StatusTarefa.PENDENTE,
        prioridade=PrioridadeTarefa.NORMAL,
        prazo_final=hoje + timedelta(days=2),
    )
    t_30d = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=projeto_id,
        criado_por_usuario_id=usuario_id,
        titulo="Tarefa Próximos 30 dias",
        status=StatusTarefa.PENDENTE,
        prioridade=PrioridadeTarefa.BAIXA,
        prazo_final=hoje + timedelta(days=15),
    )
    t_concluida_atrasada = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=projeto_id,
        criado_por_usuario_id=usuario_id,
        titulo="Concluída (não deve ir para atrasadas)",
        status=StatusTarefa.CONCLUIDA,
        prioridade=PrioridadeTarefa.NORMAL,
        prazo_final=hoje - timedelta(days=5),
    )

    repo = FakeRepositorioTarefasParaPrazos(
        [
            t_atrasada,
            t_hoje,
            t_semana,
            t_30d,
            t_concluida_atrasada,
        ]
    )

    uc = ObterPrazosConsolidados(repo)
    resultado = await uc.executar(espaco_id, data_referencia=hoje)

    assert resultado.total_com_prazo == 5
    assert resultado.total_atrasadas == 1
    assert resultado.total_hoje == 1
    assert resultado.total_semana == 1
    assert len(resultado.proximos_30_dias) == 1
    assert resultado.atrasadas[0].titulo == "Tarefa Atrasada"
    assert resultado.vencem_hoje[0].titulo == "Tarefa Vence Hoje"
    assert resultado.esta_semana[0].titulo == "Tarefa Esta Semana"
