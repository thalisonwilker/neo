"""Testes de integracao SQLAlchemy e Alembic para Projetos (0044)."""

from __future__ import annotations

import asyncio
import os
import sqlite3
from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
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
from neo.domain.projetos import (
    ChaveIdempotencia,
    ChaveIdempotenciaConflitanteError,
    CicloVidaProjeto,
    NomeDoProjeto,
    Projeto,
)
from neo.infrastructure.db import (
    Base,
    LeitorDeEspacoSQLAlchemy,
    RepositorioDeProjetosSQLAlchemy,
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
async def db_projetos_engine(
    request: pytest.FixtureRequest,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[str, AsyncEngine]]:
    """Engine async em SQLite ou PostgreSQL (quando ativo)."""
    if request.param == "sqlite":
        db_file = tmp_path / "projetos_test.db"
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
                "TRUNCATE TABLE projeto_configuracoes, projetos, espacos, usuarios, "
                "emails_autorizados CASCADE"
            )
        )
    try:
        yield "postgres", engine
    finally:
        await engine.dispose()


def test_0044_AC_5_alembic_0003_upgrade_downgrade_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Migration 0003 cria projetos + projeto_configuracoes e reverte limpo para 0002."""
    db_file = tmp_path / "mig_0003.db"
    monkeypatch.setenv("NEO_DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    cfg = _alembic_config()

    command.upgrade(cfg, "0002_espaco_meta_e_agentes")
    command.upgrade(cfg, "head")
    con = sqlite3.connect(db_file)
    tabelas = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    assert {"projetos", "projeto_configuracoes"} <= tabelas

    command.downgrade(cfg, "0002_espaco_meta_e_agentes")
    con = sqlite3.connect(db_file)
    tabelas_pos = {
        row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    con.close()
    assert "projetos" not in tabelas_pos
    assert "projeto_configuracoes" not in tabelas_pos
    command.upgrade(cfg, "head")


async def test_0044_AC_5_AC_8_persiste_atomico_rollback_e_contagem_real(
    db_projetos_engine: tuple[str, AsyncEngine],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, engine = db_projetos_engine
    session_factory = criar_session_factory(engine)
    repo_u = RepositorioDeUsuariosSQLAlchemy(session_factory)
    repo_p = RepositorioDeProjetosSQLAlchemy(session_factory)
    leitor = LeitorDeEspacoSQLAlchemy(session_factory)

    usuario, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(IdentidadeExterna("u_proj"), Email("proj@neo.app"))
    )
    espaco = usuario.concluir_primeiro_acesso(
        NomeDeExibicao("Ana"),
        NomeDoEspaco("Trabalho"),
        TipoEspaco.TRABALHO,
    )
    await repo_u.salvar_primeiro_acesso(usuario, espaco)

    resumo = await leitor.obter_espaco_do_usuario(espaco.id, usuario.id)
    assert resumo is not None and resumo.tipo == "trabalho"
    assert await leitor.obter_espaco_do_usuario(espaco.id, uuid4()) is None

    # Criacao atomica + contagem real de projetos_ativos no Espaco
    p1 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Portal"),
        estimativa_horas=None,
        chave_idempotencia=ChaveIdempotencia("idemp-1"),
    )
    salvo, criado = await repo_p.criar_com_configuracao(p1)
    assert criado is True
    assert salvo.id == p1.id

    lido = await repo_p.buscar_por_id_no_espaco(espaco.id, p1.id)
    assert lido is not None and lido.configuracao.tarefas is True

    usuario_atualizado = await repo_u.buscar_por_identidade(IdentidadeExterna("u_proj"))
    assert usuario_atualizado is not None
    assert usuario_atualizado.espacos[0].projetos_ativos == 1

    # Replay idempotente retorna existente sem duplicar; payload diferente dispara conflito
    p1_dup = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Portal"),
        chave_idempotencia=ChaveIdempotencia("idemp-1"),
    )
    replay, criado_dup = await repo_p.criar_com_configuracao(p1_dup)
    assert criado_dup is False and replay.id == p1.id

    p1_conflito = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Portal Diferente"),
        chave_idempotencia=ChaveIdempotencia("idemp-1"),
    )
    with pytest.raises(ChaveIdempotenciaConflitanteError):
        await repo_p.criar_com_configuracao(p1_conflito)

    # Prova de rollback completo em falha parcial apos inserir `projetos`
    p2 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Rollback"),
        ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
        data_inicio=date(2026, 12, 1),
        prazo_final=date(2026, 12, 31),
    )
    from neo.infrastructure.db import repositories as repo_mod

    original_converter = repo_mod._projeto_para_orm

    def _falhar_na_config(proj: Projeto) -> tuple[object, object]:
        p_orm, c_orm = original_converter(proj)
        c_orm.projeto_id = (
            uuid4()
        )  # Violacao de FK em projeto_configuracoes apos INSERT em projetos
        return p_orm, c_orm

    monkeypatch.setattr(repo_mod, "_projeto_para_orm", _falhar_na_config)
    with pytest.raises(IntegrityError):
        await repo_p.criar_com_configuracao(p2)
    monkeypatch.setattr(repo_mod, "_projeto_para_orm", original_converter)

    # Nenhum Projeto orfao deve existir em `projetos`
    assert await repo_p.buscar_por_id_no_espaco(espaco.id, p2.id) is None


async def test_0044_AC_5_constraints_sql_e_cascade(
    db_projetos_engine: tuple[str, AsyncEngine],
) -> None:
    _, engine = db_projetos_engine
    session_factory = criar_session_factory(engine)
    repo_u = RepositorioDeUsuariosSQLAlchemy(session_factory)
    repo_p = RepositorioDeProjetosSQLAlchemy(session_factory)

    usuario, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(IdentidadeExterna("u_sql"), Email("sql@neo.app"))
    )
    espaco = usuario.concluir_primeiro_acesso(
        NomeDeExibicao("Ana"),
        NomeDoEspaco("Trabalho"),
        TipoEspaco.TRABALHO,
    )
    await repo_u.salvar_primeiro_acesso(usuario, espaco)

    projeto = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usuario.id,
        nome=NomeDoProjeto("Cascade"),
        estimativa_horas=None,
    )
    await repo_p.criar_com_configuracao(projeto)

    # CheckConstraint recusa estimativa negativa direto no SQL
    async with engine.begin() as conn:
        with pytest.raises(IntegrityError):
            await conn.execute(
                text("UPDATE projetos SET estimativa_horas = -1 WHERE id = :pid"),
                {"pid": projeto.id.hex if engine.dialect.name == "sqlite" else projeto.id},
            )

    # ON DELETE CASCADE ao remover Espaco remove Projeto e Configuracao
    async with engine.begin() as conn:
        await conn.execute(
            text("DELETE FROM espacos WHERE id = :eid"),
            {"eid": espaco.id.hex if engine.dialect.name == "sqlite" else espaco.id},
        )
    assert await repo_p.buscar_por_id_no_espaco(espaco.id, projeto.id) is None
    _ = Decimal(1)


async def test_0045_AC_2_AC_3_AC_8_listar_por_espaco_repositorio_sqlalchemy(
    db_projetos_engine: tuple[str, AsyncEngine],
) -> None:
    from neo.domain.projetos import (
        CampoOrdenacaoProjeto,
        CriteriosListagemProjetos,
        DirecaoOrdenacao,
        PrioridadeProjeto,
        StatusProjeto,
        TipoProjeto,
    )

    _, engine = db_projetos_engine
    session_factory = criar_session_factory(engine)
    repo_u = RepositorioDeUsuariosSQLAlchemy(session_factory)
    repo_p = RepositorioDeProjetosSQLAlchemy(session_factory)

    # 1. Cria usuario e espaco A (trabalho)
    u_a, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(IdentidadeExterna(f"u_list_{uuid4().hex[:6]}"), Email("list_a@neo.app"))
    )
    espaco_a = u_a.concluir_primeiro_acesso(
        NomeDeExibicao("User A"),
        NomeDoEspaco("Trabalho A"),
        TipoEspaco.TRABALHO,
    )
    await repo_u.salvar_primeiro_acesso(u_a, espaco_a)

    # 2. Cria espaco B para testar isolamento multi-tenant
    u_b, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(IdentidadeExterna(f"u_b_{uuid4().hex[:6]}"), Email("list_b@neo.app"))
    )
    espaco_b = u_b.concluir_primeiro_acesso(
        NomeDeExibicao("User B"),
        NomeDoEspaco("Trabalho B"),
        TipoEspaco.TRABALHO,
    )
    await repo_u.salvar_primeiro_acesso(u_b, espaco_b)

    proj_b = Projeto.criar(
        espaco_id=espaco_b.id,
        criado_por_usuario_id=u_b.id,
        nome=NomeDoProjeto("Projeto Espaco B"),
    )
    await repo_p.criar_com_configuracao(proj_b)

    # 3. Cria 3 projetos no espaco A:
    #    p1: "Sistema de Cobranca" (comercial, em_andamento)
    #    p2: "Portal do Cliente" (desenvolvimento_software, planejamento)
    #    p3: "Pesquisa de Mercado" (pesquisa, concluido)
    p1 = Projeto.criar(
        espaco_id=espaco_a.id,
        criado_por_usuario_id=u_a.id,
        nome=NomeDoProjeto("Sistema de Cobranca"),
        tipo=TipoProjeto.COMERCIAL,
        prioridade=PrioridadeProjeto.ALTA,
    )
    p1.status = StatusProjeto.EM_ANDAMENTO

    p2 = Projeto.criar(
        espaco_id=espaco_a.id,
        criado_por_usuario_id=u_a.id,
        nome=NomeDoProjeto("Portal do Cliente"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        prioridade=PrioridadeProjeto.NORMAL,
    )

    p3 = Projeto.criar(
        espaco_id=espaco_a.id,
        criado_por_usuario_id=u_a.id,
        nome=NomeDoProjeto("Pesquisa de Mercado"),
        tipo=TipoProjeto.PESQUISA,
        prioridade=PrioridadeProjeto.BAIXA,
    )
    p3.status = StatusProjeto.CONCLUIDO

    await repo_p.criar_com_configuracao(p1)
    await repo_p.criar_com_configuracao(p2)
    await repo_p.criar_com_configuracao(p3)

    # 4. Listagem padrao sem filtros
    res_padrao = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(pagina=1, tamanho_pagina=20),
    )
    assert res_padrao.total_geral == 3
    assert res_padrao.total_filtrado == 3
    assert res_padrao.total_ativos == 2  # p1 e p2
    assert len(res_padrao.itens) == 3
    # Nao deve conter o projeto do espaco B (isolamento estrito)
    assert all(item.espaco_id == espaco_a.id for item in res_padrao.itens)

    # 5. Busca textual case-insensitive ("cliente")
    res_busca = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(busca="cliente"),
    )
    assert res_busca.total_geral == 3
    assert res_busca.total_filtrado == 1
    assert res_busca.total_ativos == 2
    assert res_busca.itens[0].nome.valor == "Portal do Cliente"

    # 6. Filtro por status ativo (em_andamento)
    res_status = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(status=StatusProjeto.EM_ANDAMENTO),
    )
    assert res_status.total_filtrado == 1
    assert res_status.itens[0].nome.valor == "Sistema de Cobranca"

    # 7. Filtro por tipo (pesquisa)
    res_tipo = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(tipo=TipoProjeto.PESQUISA),
    )
    assert res_tipo.total_filtrado == 1
    assert res_tipo.itens[0].nome.valor == "Pesquisa de Mercado"

    # 8. Ordenacao deterministica por nome ASC (desempate por id)
    res_ord = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(
            ordenar_por=CampoOrdenacaoProjeto.NOME,
            ordem=DirecaoOrdenacao.ASC,
        ),
    )
    nomes = [item.nome.valor for item in res_ord.itens]
    assert nomes == ["Pesquisa de Mercado", "Portal do Cliente", "Sistema de Cobranca"]

    # 9. Paginacao com tamanho 2
    res_p1 = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(
            pagina=1,
            tamanho_pagina=2,
            ordenar_por=CampoOrdenacaoProjeto.NOME,
            ordem=DirecaoOrdenacao.ASC,
        ),
    )
    assert len(res_p1.itens) == 2
    assert res_p1.total_paginas == 2
    assert res_p1.itens[0].nome.valor == "Pesquisa de Mercado"
    assert res_p1.itens[1].nome.valor == "Portal do Cliente"

    res_p2 = await repo_p.listar_por_espaco(
        espaco_a.id,
        CriteriosListagemProjetos(
            pagina=2,
            tamanho_pagina=2,
            ordenar_por=CampoOrdenacaoProjeto.NOME,
            ordem=DirecaoOrdenacao.ASC,
        ),
    )
    assert len(res_p2.itens) == 1
    assert res_p2.itens[0].nome.valor == "Sistema de Cobranca"

