"""Testes unitários do agregado Reunião."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from neo.domain.reunioes import (
    DadosReuniaoInvalidosError,
    Reuniao,
    StatusReuniao,
)


def test_criar_reuniao_valida_com_valores_padrao():
    espaco_id = uuid4()
    usuario_id = uuid4()
    agora = datetime.now(UTC)
    fim = agora + timedelta(hours=1)

    reuniao = Reuniao.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario_id,
        titulo="Daily Scrum",
        data_inicio=agora,
        data_fim=fim,
        link_url="https://meet.google.com/abc-defg-hij",
    )
    assert reuniao.espaco_id == espaco_id
    assert reuniao.criado_por_usuario_id == usuario_id
    assert reuniao.titulo == "Daily Scrum"
    assert reuniao.status == StatusReuniao.AGENDADA
    assert reuniao.link_url == "https://meet.google.com/abc-defg-hij"


def test_rejeita_titulo_e_url_invalidos():
    espaco_id = uuid4()
    usuario_id = uuid4()
    agora = datetime.now(UTC)

    with pytest.raises(DadosReuniaoInvalidosError, match="obrigatório"):
        Reuniao.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            titulo=None,  # type: ignore
            data_inicio=agora,
        )

    with pytest.raises(DadosReuniaoInvalidosError, match="não pode ser vazio"):
        Reuniao.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            titulo="",
            data_inicio=agora,
        )

    with pytest.raises(DadosReuniaoInvalidosError, match="URL válida"):
        Reuniao.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            titulo="Reunião",
            data_inicio=agora,
            link_url="not-a-valid-url",
        )


def test_rejeita_termino_anterior_ao_inicio():
    espaco_id = uuid4()
    usuario_id = uuid4()
    agora = datetime.now(UTC)
    passado = agora - timedelta(minutes=30)

    with pytest.raises(DadosReuniaoInvalidosError, match="não pode ser anterior"):
        Reuniao.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            titulo="Reunião",
            data_inicio=agora,
            data_fim=passado,
        )


def test_transicoes_status_reuniao():
    espaco_id = uuid4()
    usuario_id = uuid4()
    agora = datetime.now(UTC)

    reuniao = Reuniao.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario_id,
        titulo="Planejamento",
        data_inicio=agora,
    )
    assert reuniao.status == StatusReuniao.AGENDADA

    reuniao.marcar_realizada()
    assert reuniao.status == StatusReuniao.REALIZADA

    reuniao.reabrir()
    assert reuniao.status == StatusReuniao.AGENDADA

    reuniao.cancelar()
    assert reuniao.status == StatusReuniao.CANCELADA
