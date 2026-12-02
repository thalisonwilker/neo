"""Testes unitários do agregado Épico."""

from datetime import date
from uuid import uuid4

import pytest

from neo.domain.epicos import (
    DadosEpicoInvalidosError,
    Epico,
    StatusEpico,
)


def test_criar_epico_valido_com_valores_padrao():
    projeto_id = uuid4()
    epico = Epico.criar(
        projeto_id=projeto_id,
        titulo="Iniciativa de Autenticação",
    )
    assert epico.projeto_id == projeto_id
    assert epico.titulo == "Iniciativa de Autenticação"
    assert epico.status == StatusEpico.PLANEJAMENTO
    assert epico.descricao is None
    assert epico.percentual_conclusao == 0.0


def test_rejeita_titulo_invalido_epico():
    projeto_id = uuid4()
    with pytest.raises(DadosEpicoInvalidosError, match="obrigatório"):
        Epico.criar(projeto_id=projeto_id, titulo=None)  # type: ignore

    with pytest.raises(DadosEpicoInvalidosError, match="não pode ser vazio"):
        Epico.criar(projeto_id=projeto_id, titulo="   ")

    with pytest.raises(DadosEpicoInvalidosError, match="máximo 150"):
        Epico.criar(projeto_id=projeto_id, titulo="A" * 151)


def test_rejeita_descricao_excessiva_epico():
    projeto_id = uuid4()
    with pytest.raises(DadosEpicoInvalidosError, match="máximo 5000"):
        Epico.criar(
            projeto_id=projeto_id,
            titulo="Épico",
            descricao="X" * 5001,
        )


def test_valida_periodo_epico():
    projeto_id = uuid4()
    with pytest.raises(DadosEpicoInvalidosError, match="não pode ser anterior"):
        Epico.criar(
            projeto_id=projeto_id,
            titulo="Épico datas",
            data_inicio=date(2026, 12, 10),
            data_alvo=date(2026, 12, 5),
        )


def test_calculo_percentual_conclusao_epico():
    projeto_id = uuid4()
    epico = Epico.criar(projeto_id=projeto_id, titulo="Épico Progresso")
    assert epico.percentual_conclusao == 0.0

    epico.total_tarefas = 10
    epico.tarefas_concluidas = 3
    assert epico.percentual_conclusao == 30.0

    epico.tarefas_concluidas = 7
    assert epico.percentual_conclusao == 70.0


def test_atualizar_epico_e_alterar_status():
    projeto_id = uuid4()
    epico = Epico.criar(projeto_id=projeto_id, titulo="Original")

    epico.atualizar(
        titulo="Atualizado",
        descricao="Nova desc",
        status=StatusEpico.EM_ANDAMENTO,
        data_inicio=date(2026, 12, 1),
        data_alvo=date(2026, 12, 31),
    )
    assert epico.titulo == "Atualizado"
    assert epico.descricao == "Nova desc"
    assert epico.status == StatusEpico.EM_ANDAMENTO

    epico.alterar_status(StatusEpico.CONCLUIDO)
    assert epico.status == StatusEpico.CONCLUIDO
