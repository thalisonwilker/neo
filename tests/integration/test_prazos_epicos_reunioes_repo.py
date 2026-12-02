"""Testes de integracao dos repositorios de Epicos e Reunioes e migration 0006."""

import sqlite3
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from neo.domain.epicos import Epico, StatusEpico
from neo.domain.reunioes import Reuniao, StatusReuniao
from neo.infrastructure.db.base import Base
from neo.infrastructure.db.models import (
    EspacoORM,
    ProjetoConfiguracaoORM,
    ProjetoORM,
    UsuarioORM,
)
from neo.infrastructure.db.repositories import (
    RepositorioDeEpicosSQLAlchemy,
    RepositorioDeReunioesSQLAlchemy,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"


def _alembic_config() -> Config:
    return Config(str(ALEMBIC_INI))


def test_alembic_0006_upgrade_downgrade_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Migration 0006 cria epicos e reunioes e reverte limpo para 0005."""
    db_file = tmp_path / "mig_0006.db"
    monkeypatch.setenv("NEO_DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    cfg = _alembic_config()

    command.upgrade(cfg, "0005_gestao_tarefas")
    command.upgrade(cfg, "head")

    con = sqlite3.connect(db_file)
    tabelas = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    colunas_tarefas = {row[1] for row in con.execute("PRAGMA table_info(tarefas)")}
    con.close()

    assert "epicos" in tabelas
    assert "reunioes" in tabelas
    assert "epico_id" in colunas_tarefas

    command.downgrade(cfg, "0005_gestao_tarefas")
    con = sqlite3.connect(db_file)
    tabelas_pos = {
        row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    colunas_tarefas_pos = {row[1] for row in con.execute("PRAGMA table_info(tarefas)")}
    con.close()

    assert "epicos" not in tabelas_pos
    assert "reunioes" not in tabelas_pos
    assert "epico_id" not in colunas_tarefas_pos


@pytest.fixture
async def session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    yield factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_repositorio_epicos_crud_e_listagem(session_factory):
    repo = RepositorioDeEpicosSQLAlchemy(session_factory)
    espaco_id = uuid4()
    usuario_id = uuid4()
    projeto_id = uuid4()
    agora = datetime.now(UTC)

    async with session_factory() as session, session.begin():
        u = UsuarioORM(
            id=usuario_id,
            clerk_user_id="user_test",
            email="user@test.com",
            criado_em=agora,
        )
        e = EspacoORM(
            id=espaco_id,
            usuario_id=usuario_id,
            nome="Espaco",
            tipo="trabalho",
            meta_semanal=30,
            criado_em=agora,
        )
        p = ProjetoORM(
            id=projeto_id,
            espaco_id=espaco_id,
            criado_por_usuario_id=usuario_id,
            nome="Projeto Teste",
            tipo="desenvolvimento_software",
            ciclo_vida="evolucao_continua",
            status="em_andamento",
            prioridade="normal",
            metodologia="kanban",
            criado_em=agora,
            atualizado_em=agora,
        )
        p_cfg = ProjetoConfiguracaoORM(
            projeto_id=projeto_id,
            criado_em=agora,
            atualizado_em=agora,
        )
        session.add_all([u, e, p, p_cfg])

    epico = Epico.criar(
        projeto_id=projeto_id,
        titulo="Épico Integração",
        descricao="Desc",
        data_inicio=date(2026, 12, 1),
        data_alvo=date(2026, 12, 31),
    )
    await repo.salvar(epico)

    obtido = await repo.obter_por_id(epico.id)
    assert obtido is not None
    assert obtido.titulo == "Épico Integração"

    lista = await repo.listar_por_espaco(espaco_id)
    assert len(lista) == 1
    assert lista[0].id == epico.id

    epico.atualizar(titulo="Épico Atualizado", status=StatusEpico.CONCLUIDO)
    await repo.salvar(epico)

    atualizado = await repo.obter_por_id(epico.id)
    assert atualizado is not None
    assert atualizado.titulo == "Épico Atualizado"
    assert atualizado.status == StatusEpico.CONCLUIDO

    await repo.excluir(epico.id)
    assert await repo.obter_por_id(epico.id) is None


@pytest.mark.asyncio
async def test_repositorio_reunioes_crud_e_listagem(session_factory):
    repo = RepositorioDeReunioesSQLAlchemy(session_factory)
    espaco_id = uuid4()
    usuario_id = uuid4()
    agora = datetime.now(UTC)

    async with session_factory() as session, session.begin():
        u = UsuarioORM(
            id=usuario_id,
            clerk_user_id="user_test_2",
            email="user2@test.com",
            criado_em=agora,
        )
        e = EspacoORM(
            id=espaco_id,
            usuario_id=usuario_id,
            nome="Espaco 2",
            tipo="trabalho",
            meta_semanal=30,
            criado_em=agora,
        )
        session.add_all([u, e])

    reuniao = Reuniao.criar(
        espaco_id=espaco_id,
        criado_por_usuario_id=usuario_id,
        titulo="Daily Reunião",
        data_inicio=agora,
        data_fim=agora + timedelta(minutes=30),
        link_url="https://meet.google.com/xyz-123",
    )
    await repo.salvar(reuniao)

    obtida = await repo.obter_por_id(reuniao.id)
    assert obtida is not None
    assert obtida.titulo == "Daily Reunião"
    assert obtida.status == StatusReuniao.AGENDADA

    lista = await repo.listar_por_espaco(espaco_id)
    assert len(lista) == 1
    assert lista[0].id == reuniao.id

    reuniao.marcar_realizada()
    await repo.salvar(reuniao)

    atualizada = await repo.obter_por_id(reuniao.id)
    assert atualizada is not None
    assert atualizada.status == StatusReuniao.REALIZADA

    await repo.excluir(reuniao.id)
    assert await repo.obter_por_id(reuniao.id) is None
