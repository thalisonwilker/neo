"""Testes unitarios do dominio para ConfiguracaoDeProjetosDoEspaco (0046)."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from neo.domain.projetos import (
    BalancoCargaHorariaEspaco,
    CicloVidaProjeto,
    ConfiguracaoDeProjetosDoEspaco,
    DadosProjetoInvalidosError,
    MetodologiaProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    SobrecargaDeCargaHorariaRestritivaError,
    StatusProjeto,
    TipoProjeto,
)


def test_0046_AC_2_a_AC_8_configuracao_padrao_e_atualizacao() -> None:
    """ConfiguracaoDeProjetosDoEspaco inicializa com defaults e atualiza pontualmente."""
    espaco_id = uuid4()
    t0 = datetime(2026, 11, 29, 10, 0, tzinfo=UTC)
    cfg = ConfiguracaoDeProjetosDoEspaco.criar_padrao(espaco_id, agora=t0)

    assert cfg.espaco_id == espaco_id
    assert cfg.padroes.tipo == TipoProjeto.DESENVOLVIMENTO_SOFTWARE
    assert cfg.padroes.ciclo_vida == CicloVidaProjeto.EVOLUCAO_CONTINUA
    assert cfg.padroes.metodologia == MetodologiaProjeto.KANBAN
    assert cfg.padroes.prioridade == PrioridadeProjeto.NORMAL
    assert cfg.recursos_padrao.tarefas is True
    assert cfg.recursos_padrao.controle_financeiro is False
    assert cfg.politica_carga_horaria == PoliticaCargaHoraria.ALERTA
    assert cfg.alertas.ativo is True
    assert cfg.alertas.dias_antecedencia == 7
    assert cfg.visibilidade.status_padrao == (
        StatusProjeto.PLANEJAMENTO,
        StatusProjeto.EM_ANDAMENTO,
        StatusProjeto.PAUSADO,
    )
    assert cfg.arquivamento.ativo is False
    assert cfg.criado_em == t0
    assert cfg.atualizado_em == t0

    # Atualiza apenas politica_carga_horaria e padroes
    t1 = datetime(2026, 11, 29, 11, 0, tzinfo=UTC)
    novos_padroes = PadroesNovosProjetos(
        tipo=TipoProjeto.COMERCIAL,
        ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
        metodologia=MetodologiaProjeto.SCRUM,
        prioridade=PrioridadeProjeto.ALTA,
    )
    cfg.atualizar(
        padroes=novos_padroes,
        politica_carga_horaria=PoliticaCargaHoraria.RESTRITIVA,
        agora=t1,
    )

    assert cfg.padroes == novos_padroes
    assert cfg.politica_carga_horaria == PoliticaCargaHoraria.RESTRITIVA
    assert cfg.recursos_padrao.tarefas is True  # Inalterado
    assert cfg.atualizado_em == t1


def test_0046_AC_4_politica_carga_horaria_parse_e_balanco() -> None:
    """PoliticaCargaHoraria valida strings e BalancoCargaHoraria calcula metricas."""
    assert PoliticaCargaHoraria.parse("livre") == PoliticaCargaHoraria.LIVRE
    assert PoliticaCargaHoraria.parse(" ALERTA ") == PoliticaCargaHoraria.ALERTA
    assert PoliticaCargaHoraria.parse("RESTRITIVA") == PoliticaCargaHoraria.RESTRITIVA

    with pytest.raises(DadosProjetoInvalidosError, match="carga horária"):
        PoliticaCargaHoraria.parse("invalida")

    with pytest.raises(DadosProjetoInvalidosError, match="carga horária"):
        PoliticaCargaHoraria.parse(123)  # type: ignore[arg-type]

    # Teste de BalancoCargaHorariaEspaco
    balanco = BalancoCargaHorariaEspaco(
        meta_semanal_espaco=Decimal(30),
        horas_alocadas_projetos=Decimal(25),
        horas_disponiveis=Decimal(5),
        percentual_comprometimento=Decimal("83.33"),
        em_sobrecarga=False,
        projetos_continuos_sem_meta=2,
        politica=PoliticaCargaHoraria.RESTRITIVA,
    )
    assert balanco.em_sobrecarga is False
    assert balanco.horas_disponiveis == Decimal(5)

    # Sobrecarga
    balanco_sobrecarga = BalancoCargaHorariaEspaco(
        meta_semanal_espaco=Decimal(30),
        horas_alocadas_projetos=Decimal(35),
        horas_disponiveis=Decimal(-5),
        percentual_comprometimento=Decimal("116.67"),
        em_sobrecarga=True,
        projetos_continuos_sem_meta=0,
        politica=PoliticaCargaHoraria.ALERTA,
    )
    assert balanco_sobrecarga.em_sobrecarga is True


def test_0046_AC_6_validacoes_alertas_prazo() -> None:
    """PoliticaAlertasPrazo exige dias_antecedencia entre 1 e 365."""
    p_ok = PoliticaAlertasPrazo(dias_antecedencia=15)
    assert p_ok.dias_antecedencia == 15

    with pytest.raises(DadosProjetoInvalidosError, match="entre 1 e 365"):
        PoliticaAlertasPrazo(dias_antecedencia=0)

    with pytest.raises(DadosProjetoInvalidosError, match="entre 1 e 365"):
        PoliticaAlertasPrazo(dias_antecedencia=366)

    with pytest.raises(DadosProjetoInvalidosError, match="entre 1 e 365"):
        PoliticaAlertasPrazo(dias_antecedencia=-1)


def test_0046_AC_7_validacoes_visibilidade() -> None:
    """PoliticaVisibilidadeListagem rejeita tupla vazia de status."""
    v_ok = PoliticaVisibilidadeListagem(status_padrao=(StatusProjeto.EM_ANDAMENTO,))
    assert v_ok.status_padrao == (StatusProjeto.EM_ANDAMENTO,)

    with pytest.raises(DadosProjetoInvalidosError, match="Pelo menos um status"):
        PoliticaVisibilidadeListagem(status_padrao=())


def test_0046_AC_8_validacoes_arquivamento() -> None:
    """PoliticaArquivamento valida dias estritamente positivos quando informados."""
    arq_ok = PoliticaArquivamento(
        ativo=True,
        dias_apos_conclusao=60,
        dias_apos_cancelamento=15,
        dias_inatividade=120,
    )
    assert arq_ok.dias_apos_conclusao == 60

    with pytest.raises(DadosProjetoInvalidosError, match="maior ou igual a 1"):
        PoliticaArquivamento(dias_apos_conclusao=0)

    with pytest.raises(DadosProjetoInvalidosError, match="maior ou igual a 1"):
        PoliticaArquivamento(dias_apos_cancelamento=-5)

    with pytest.raises(DadosProjetoInvalidosError, match="maior ou igual a 1"):
        PoliticaArquivamento(dias_inatividade=0)


def test_0046_AC_5_erro_sobrecarga_restritiva() -> None:
    """SobrecargaDeCargaHorariaRestritivaError possui codigo sobrecarga_de_horas."""
    err = SobrecargaDeCargaHorariaRestritivaError()
    assert err.codigo == "sobrecarga_de_horas"
    assert err.campo == "meta_semanal_horas"
