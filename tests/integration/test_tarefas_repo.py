"""Testes de integracao SQLAlchemy e Alembic para Tarefas (0047)."""

from __future__ import annotations

import asyncio
import os
import sqlite3
from collections.abc import AsyncIterator
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

import neo.infrastructure.db.models  # noqa: F401
from neo.domain.identidade import (
    Email,
    IdentidadeExterna,
    NomeDeExibicao,
    NomeDoEspaco,
    TipoEspaco,
    Usuario,
)
from neo.domain.projetos import NomeDoProjeto, Projeto
from neo.domain.tarefas import (
    CampoOrdenacaoTarefa,
    CriteriosListagemTarefas,
    DirecaoOrdenacao,
    PrioridadeTarefa,
    StatusTarefa,
    Tarefa,
)
from neo.infrastructure.db import (
    Base,
    LeitorDeProjetosSQLAlchemy,
    RepositorioDeProjetosSQLAlchemy,
    RepositorioDeTarefasSQLAlchemy,
    RepositorioDeUsuariosSQLAlchemy,
    criar_engine,
    criar_session_factory,
    verificar_conexao_banco,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
DEFAULT_PG_TEST_URL = "postgresql+asyncpg://neo:neo@localhost:5432/neo_test"


def _alembic_config() -> Config:
    return Config(str(ALEMBIC_INI))


@pytest.fixture(params=["sqlite", "postgres"])
async def db_tarefas_engine(
    request: pytest.FixtureRequest,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[str, AsyncEngine]]:
    """Engine async em SQLite ou PostgreSQL (quando ativo)."""
    if request.param == "sqlite":
        db_file = tmp_path / "tarefas_test.db"
        engine = criar_engine(f"sqlite+aiosqlite:///{db_file}")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        try:
            yield "sqlite", engine
        finally:
            await engine.dispose()
        return

    pg_url = os.environ.get("NEO_TEST_DATABASE_URL", DEFAULT_PG_TEST_URL)
    engine = criar_engine(pg_url)
    try:
        conectado = await asyncio.wait_for(verificar_conexao_banco(engine), timeout=2.0)
    except TimeoutError:
        conectado = False

    if not conectado:
        await engine.dispose()
        pytest.skip("PostgreSQL indisponivel em localhost:5432")

    monkeypatch.setenv("NEO_DATABASE_URL", pg_url)
    await asyncio.to_thread(command.upgrade, _alembic_config(), "head")
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE tarefas, espaco_projetos_configuracoes, projeto_configuracoes, "
                "projetos, espacos, usuarios, emails_autorizados CASCADE"
            )
        )
    try:
        yield "postgres", engine
    finally:
        await engine.dispose()


def test_alembic_0005_upgrade_downgrade_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Migration 0005 cria tarefas e reverte limpo para 0004."""
    db_file = tmp_path / "mig_0005.db"
    monkeypatch.setenv("NEO_DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    cfg = _alembic_config()

    command.upgrade(cfg, "0004_config_modulo_projetos")
    command.upgrade(cfg, "head")

    con = sqlite3.connect(db_file)
    tabelas = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    assert "tarefas" in tabelas

    command.downgrade(cfg, "0004_config_modulo_projetos")
    con = sqlite3.connect(db_file)
    tabelas_pos = {
        row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    con.close()
    assert "tarefas" not in tabelas_pos

    # Re-upgrade para head
    command.upgrade(cfg, "head")


async def _criar_usuario_espaco_projeto(session_factory):
    repo_u = RepositorioDeUsuariosSQLAlchemy(session_factory)
    repo_p = RepositorioDeProjetosSQLAlchemy(session_factory)

    identidade = IdentidadeExterna(f"clerk_tarefas_{uuid4().hex[:8]}")
    usuario, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(identidade, Email(f"{identidade.clerk_user_id}@neo.app"))
    )
    espaco = usuario.concluir_primeiro_acesso(
        NomeDeExibicao("Dev"),
        NomeDoEspaco("Espaço Trabalho"),
        TipoEspaco.TRABALHO,
    )
    await repo_u.salvar_primeiro_acesso(usuario, espaco)

    projeto = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Projeto Tarefas"),
    )
    salvo, _ = await repo_p.criar_com_configuracao(projeto)
    return usuario, espaco, salvo


@pytest.mark.asyncio
async def test_repositorio_tarefas_crud_e_listagem(db_tarefas_engine) -> None:
    _, engine = db_tarefas_engine
    sf = criar_session_factory(engine)
    usuario, espaco, projeto = await _criar_usuario_espaco_projeto(sf)

    repo_t = RepositorioDeTarefasSQLAlchemy(sf)
    leitor_p = LeitorDeProjetosSQLAlchemy(sf)

    # 1. LeitorDeProjetosSQLAlchemy
    resumo = await leitor_p.obter_projeto_para_tarefas(espaco.id, projeto.id)
    assert resumo is not None
    assert resumo.id == projeto.id
    assert resumo.recurso_tarefas_habilitado is True
    assert resumo.elegivel_para_novas_tarefas is True

    elegiveis = await leitor_p.listar_projetos_elegiveis(espaco.id)
    assert len(elegiveis) == 1
    assert elegiveis[0].id == projeto.id

    # 2. Salvar Tarefa
    tarefa1 = Tarefa.criar(
        espaco_id=espaco.id,
        projeto_id=projeto.id,
        criado_por_usuario_id=usuario.id,
        titulo="Tarefa 1",
        descricao="Descricao 1",
        prioridade=PrioridadeTarefa.ALTA,
        status=StatusTarefa.PENDENTE,
        prazo_final=date.today() - timedelta(days=2),  # Atrasada
        estimativa_horas=Decimal("8.00"),
        chave_idempotencia="idemp-repo-1",
    )
    await repo_t.salvar(tarefa1)

    tarefa2 = Tarefa.criar(
        espaco_id=espaco.id,
        projeto_id=projeto.id,
        criado_por_usuario_id=usuario.id,
        titulo="Tarefa 2",
        status=StatusTarefa.CONCLUIDA,
        estimativa_horas=Decimal("4.00"),
    )
    await repo_t.salvar(tarefa2)

    # 3. Obter por ID
    obtida = await repo_t.obter_por_id(espaco.id, tarefa1.id)
    assert obtida is not None
    assert obtida.titulo == "Tarefa 1"
    assert obtida.nome_projeto == "Projeto Tarefas"
    assert obtida.chave_idempotencia == "idemp-repo-1"

    # 4. Obter por idempotência
    por_idemp = await repo_t.obter_por_idempotencia(espaco.id, "idemp-repo-1")
    assert por_idemp is not None
    assert por_idemp.id == tarefa1.id

    # 5. Listar e ordenar
    itens, total = await repo_t.listar(
        espaco.id,
        CriteriosListagemTarefas(
            projeto_id=projeto.id,
            ordenar_por=CampoOrdenacaoTarefa.TITULO,
            ordem=DirecaoOrdenacao.ASC,
        ),
    )
    assert total == 2
    assert len(itens) == 2
    assert itens[0].titulo == "Tarefa 1"
    assert itens[1].titulo == "Tarefa 2"

    # Busca textual
    itens_busca, total_busca = await repo_t.listar(
        espaco.id,
        CriteriosListagemTarefas(busca="Tarefa 2"),
    )
    assert total_busca == 1
    assert itens_busca[0].id == tarefa2.id

    # 6. Indicadores
    ind = await repo_t.obter_indicadores(espaco.id, projeto.id)
    assert ind.total == 2
    assert ind.pendentes == 1
    assert ind.concluidas == 1
    assert ind.atrasadas == 1  # tarefa1 tem prazo ontem
    assert ind.percentual_conclusao == 50.0

    # 7. Excluir
    await repo_t.excluir(espaco.id, tarefa2.id)
    assert await repo_t.obter_por_id(espaco.id, tarefa2.id) is None
    ind_pos = await repo_t.obter_indicadores(espaco.id, projeto.id)
    assert ind_pos.total == 1
    assert ind_pos.concluidas == 0
    assert ind_pos.percentual_conclusao == 0.0
