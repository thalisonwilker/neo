"""Testes unitarios do dominio de Tarefas (0047)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest

from neo.domain.tarefas.entities import Tarefa, calcular_hash_payload_tarefa
from neo.domain.tarefas.errors import (
    DadosTarefaInvalidosError,
    TransferenciaMesmoProjetoError,
)
from neo.domain.tarefas.value_objects import (
    CampoOrdenacaoTarefa,
    ChaveIdempotenciaTarefa,
    CriteriosListagemTarefas,
    DirecaoOrdenacao,
    IndicadoresTarefas,
    PrioridadeTarefa,
    StatusTarefa,
    hoje_oficial,
)


def test_criar_tarefa_valida_com_valores_padrao() -> None:
    proj_id = uuid4()
    user_id = uuid4()
    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=proj_id,
        criado_por_usuario_id=user_id,
        titulo="  Minha Primeira Tarefa  ",
    )
    assert tarefa.titulo == "Minha Primeira Tarefa"
    assert tarefa.projeto_id == proj_id
    assert tarefa.criado_por_usuario_id == user_id
    assert tarefa.status == StatusTarefa.PENDENTE
    assert tarefa.prioridade == PrioridadeTarefa.NORMAL
    assert tarefa.descricao is None
    assert tarefa.data_inicio is None
    assert tarefa.prazo_final is None
    assert tarefa.estimativa_horas is None
    assert tarefa.concluido_em is None
    assert tarefa.chave_idempotencia is None
    assert tarefa.hash_idempotencia is None


def test_criar_tarefa_com_status_concluida_grava_concluido_em() -> None:
    agora = datetime.now(UTC)
    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="Tarefa Já Pronta",
        status=StatusTarefa.CONCLUIDA,
        agora=agora,
    )
    assert tarefa.status == StatusTarefa.CONCLUIDA
    assert tarefa.concluido_em == agora


def test_rejeita_titulo_vazio_ou_excessivo() -> None:
    with pytest.raises(DadosTarefaInvalidosError, match="título da tarefa é obrigatório"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="   ",
        )
    with pytest.raises(DadosTarefaInvalidosError, match="máximo 150 caracteres"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="A" * 151,
        )


def test_rejeita_descricao_excessiva() -> None:
    with pytest.raises(DadosTarefaInvalidosError, match="máximo 5000 caracteres"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="Tarefa",
            descricao="X" * 5001,
        )


def test_rejeita_prazo_final_anterior_a_data_inicio() -> None:
    inicio = date(2026, 12, 10)
    fim = date(2026, 12, 9)
    with pytest.raises(DadosTarefaInvalidosError, match="prazo final não pode ser anterior"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="Tarefa",
            data_inicio=inicio,
            prazo_final=fim,
        )


def test_valida_estimativa_horas() -> None:
    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="Tarefa",
        estimativa_horas=12.5,
    )
    assert tarefa.estimativa_horas == Decimal("12.50")

    with pytest.raises(DadosTarefaInvalidosError, match="deve estar entre"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="Tarefa",
            estimativa_horas=-1,
        )

    with pytest.raises(DadosTarefaInvalidosError, match="deve estar entre"):
        Tarefa.criar(
            espaco_id=uuid4(),
            projeto_id=uuid4(),
            criado_por_usuario_id=uuid4(),
            titulo="Tarefa",
            estimativa_horas=10000,
        )


def test_transicao_de_status_concluido_em() -> None:
    t0 = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    t1 = datetime(2026, 12, 1, 11, 0, tzinfo=UTC)
    t2 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="Tarefa",
        status=StatusTarefa.PENDENTE,
        agora=t0,
    )
    assert tarefa.concluido_em is None

    # Mudar para concluida
    tarefa.alterar_status(StatusTarefa.CONCLUIDA, agora=t1)
    assert tarefa.status == StatusTarefa.CONCLUIDA
    assert tarefa.concluido_em == t1

    # Reabrir para em_andamento
    tarefa.alterar_status(StatusTarefa.EM_ANDAMENTO, agora=t2)
    assert tarefa.status == StatusTarefa.EM_ANDAMENTO
    assert tarefa.concluido_em is None


def test_atualizar_preserva_concluido_em_quando_status_mantido() -> None:
    t0 = datetime(2026, 12, 1, 10, 0, tzinfo=UTC)
    t1 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="Tarefa",
        status=StatusTarefa.CONCLUIDA,
        agora=t0,
    )
    assert tarefa.concluido_em == t0

    tarefa.atualizar(
        titulo="Tarefa Renomeada",
        descricao="Nova descricao",
        status=StatusTarefa.CONCLUIDA,
        prioridade=PrioridadeTarefa.ALTA,
        data_inicio=None,
        prazo_final=None,
        estimativa_horas=4.0,
        agora=t1,
    )
    assert tarefa.titulo == "Tarefa Renomeada"
    assert tarefa.prioridade == PrioridadeTarefa.ALTA
    assert tarefa.concluido_em == t0  # Preservado!
    assert tarefa.atualizado_em == t1


def test_transferir_projeto() -> None:
    p1 = uuid4()
    p2 = uuid4()
    tarefa = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=p1,
        criado_por_usuario_id=uuid4(),
        titulo="Tarefa",
    )

    with pytest.raises(TransferenciaMesmoProjetoError):
        tarefa.transferir_projeto(p1)

    t_transf = datetime.now(UTC)
    tarefa.transferir_projeto(p2, agora=t_transf)
    assert tarefa.projeto_id == p2
    assert tarefa.atualizado_em == t_transf


def test_calculo_esta_atrasada() -> None:
    hoje = hoje_oficial()
    ontem = hoje - timedelta(days=1)
    amanha = hoje + timedelta(days=1)

    # Sem prazo: nunca atrasada
    t_sem_prazo = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="T",
        prazo_final=None,
    )
    assert not t_sem_prazo.esta_atrasada(hoje)

    # Prazo ontem, pendente -> atrasada
    t_ontem = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="T",
        status=StatusTarefa.PENDENTE,
        prazo_final=ontem,
    )
    assert t_ontem.esta_atrasada(hoje)

    # Prazo ontem, mas concluida ou cancelada -> nao atrasada
    t_concluida = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="T",
        status=StatusTarefa.CONCLUIDA,
        prazo_final=ontem,
    )
    assert not t_concluida.esta_atrasada(hoje)

    t_cancelada = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="T",
        status=StatusTarefa.CANCELADA,
        prazo_final=ontem,
    )
    assert not t_cancelada.esta_atrasada(hoje)

    # Prazo amanha -> nao atrasada
    t_amanha = Tarefa.criar(
        espaco_id=uuid4(),
        projeto_id=uuid4(),
        criado_por_usuario_id=uuid4(),
        titulo="T",
        status=StatusTarefa.EM_ANDAMENTO,
        prazo_final=amanha,
    )
    assert not t_amanha.esta_atrasada(hoje)


def test_indicadores_tarefas_percentual_conclusao() -> None:
    # 10 tarefas: 4 concluidas, 1 cancelada, 5 ativas
    # Denominador = 10 - 1 = 9. Concluidas = 4 -> 4/9 * 100 = 44.4%
    ind = IndicadoresTarefas.calcular(
        total=10,
        pendentes=3,
        em_andamento=2,
        bloqueadas=0,
        concluidas=4,
        canceladas=1,
        atrasadas=1,
    )
    assert ind.percentual_conclusao == 44.4

    # Denominador zero (ex.: só canceladas ou vazio) -> 0.0%
    ind_vazio = IndicadoresTarefas.calcular(
        total=2,
        pendentes=0,
        em_andamento=0,
        bloqueadas=0,
        concluidas=0,
        canceladas=2,
        atrasadas=0,
    )
    assert ind_vazio.percentual_conclusao == 0.0


def test_idempotencia_hash_e_chave() -> None:
    p_id = uuid4()
    h1 = calcular_hash_payload_tarefa(
        projeto_id=p_id,
        titulo="Tarefa",
        descricao=None,
        status=StatusTarefa.PENDENTE,
        prioridade=PrioridadeTarefa.NORMAL,
        data_inicio=None,
        prazo_final=None,
        estimativa_horas=Decimal("5.00"),
    )
    h2 = calcular_hash_payload_tarefa(
        projeto_id=p_id,
        titulo="Tarefa",
        descricao=None,
        status=StatusTarefa.PENDENTE,
        prioridade=PrioridadeTarefa.NORMAL,
        data_inicio=None,
        prazo_final=None,
        estimativa_horas=Decimal("5.00"),
    )
    assert h1 == h2

    chave = ChaveIdempotenciaTarefa("key-123")
    assert chave.valor == "key-123"
    with pytest.raises(DadosTarefaInvalidosError):
        ChaveIdempotenciaTarefa("")
    with pytest.raises(DadosTarefaInvalidosError):
        ChaveIdempotenciaTarefa("A" * 129)


def test_criterios_listagem_validacao() -> None:
    c = CriteriosListagemTarefas(pagina=1, tamanho_pagina=20)
    assert c.pagina == 1
    with pytest.raises(DadosTarefaInvalidosError):
        CriteriosListagemTarefas(pagina=0)
    with pytest.raises(DadosTarefaInvalidosError):
        CriteriosListagemTarefas(tamanho_pagina=101)
    with pytest.raises(DadosTarefaInvalidosError):
        CampoOrdenacaoTarefa.parse("invalido")
    with pytest.raises(DadosTarefaInvalidosError):
        DirecaoOrdenacao.parse("invalido")
