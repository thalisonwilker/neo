"""Testes de integracao SQLAlchemy e Alembic para Configuracoes do Modulo Projetos (0046)."""

from __future__ import annotations

import asyncio
import dataclasses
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
    CicloVidaProjeto,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    Projeto,
    RecursosModularesPadrao,
    StatusProjeto,
    TipoProjeto,
)
from neo.infrastructure.db import (
    Base,
    LeitorDeEspacoSQLAlchemy,
    RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy,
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
async def db_config_engine(
    request: pytest.FixtureRequest,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[tuple[str, AsyncEngine]]:
    """Engine async em SQLite ou PostgreSQL (quando ativo)."""
    if request.param == "sqlite":
        db_file = tmp_path / "projetos_cfg_test.db"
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
                "TRUNCATE TABLE espaco_projetos_configuracoes, projeto_configuracoes, projetos, "
                "espacos, usuarios, emails_autorizados CASCADE"
            )
        )
    try:
        yield "postgres", engine
    finally:
        await engine.dispose()


def test_alembic_0004_upgrade_downgrade_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Migration 0004 cria espaco_projetos_configuracoes e reverte limpo para 0003."""
    db_file = tmp_path / "mig_0004.db"
    monkeypatch.setenv("NEO_DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    cfg = _alembic_config()

    command.upgrade(cfg, "0003_projetos_e_configuracoes")
    command.upgrade(cfg, "head")

    con = sqlite3.connect(db_file)
    tabelas = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.close()
    assert "espaco_projetos_configuracoes" in tabelas

    command.downgrade(cfg, "0003_projetos_e_configuracoes")
    con = sqlite3.connect(db_file)
    tabelas_pos = {
        row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    con.close()
    assert "espaco_projetos_configuracoes" not in tabelas_pos

    # Re-upgrade para garantir que head funciona
    command.upgrade(cfg, "head")


async def _criar_usuario_e_espaco(
    session_factory,
    tipo: TipoEspaco = TipoEspaco.TRABALHO,
):
    repo_u = RepositorioDeUsuariosSQLAlchemy(session_factory)
    usuario, _ = await repo_u.criar_ou_obter_existente(
        Usuario.registrar(
            IdentidadeExterna(f"usr_{uuid4().hex[:8]}"),
            Email(f"usr_{uuid4().hex[:8]}@example.com"),
        )
    )
    espaco = usuario.concluir_primeiro_acesso(
        NomeDeExibicao("Owner"),
        NomeDoEspaco("Espaco Trabalho"),
        tipo,
    )
    await repo_u.salvar_primeiro_acesso(usuario, espaco)
    return usuario, espaco


@pytest.mark.asyncio
async def test_obter_ou_criar_padrao_idempotente(
    db_config_engine: tuple[str, AsyncEngine],
) -> None:
    _, engine = db_config_engine
    session_factory = criar_session_factory(engine)
    repo = RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy(session_factory)

    _, espaco = await _criar_usuario_e_espaco(session_factory)

    # Primeira chamada: cria padrão
    cfg1 = await repo.obter_ou_criar_padrao(espaco.id)
    assert cfg1.espaco_id == espaco.id
    assert cfg1.padroes.tipo == TipoProjeto.DESENVOLVIMENTO_SOFTWARE
    assert cfg1.padroes.ciclo_vida == CicloVidaProjeto.EVOLUCAO_CONTINUA
    assert cfg1.politica_carga_horaria == PoliticaCargaHoraria.ALERTA
    assert cfg1.recursos_padrao.tarefas is True
    assert set(cfg1.visibilidade.status_padrao) == {
        StatusProjeto.PLANEJAMENTO,
        StatusProjeto.EM_ANDAMENTO,
        StatusProjeto.PAUSADO,
    }

    # Segunda chamada: recupera o mesmo
    cfg2 = await repo.obter_ou_criar_padrao(espaco.id)
    assert cfg2.espaco_id == cfg1.espaco_id
    assert cfg2.politica_carga_horaria == cfg1.politica_carga_horaria
    assert cfg2.criado_em == cfg1.criado_em


@pytest.mark.asyncio
async def test_salvar_e_obter_configuracao_atualizada(
    db_config_engine: tuple[str, AsyncEngine],
) -> None:
    _, engine = db_config_engine
    session_factory = criar_session_factory(engine)
    repo = RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy(session_factory)

    _, espaco = await _criar_usuario_e_espaco(session_factory)
    cfg = await repo.obter_ou_criar_padrao(espaco.id)

    cfg.atualizar(
        padroes=PadroesNovosProjetos(
            tipo=TipoProjeto.MARKETING,
            ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
            metodologia=MetodologiaProjeto.SCRUM,
            prioridade=PrioridadeProjeto.ALTA,
        ),
        recursos_padrao=RecursosModularesPadrao(
            tarefas=True,
            epicos=False,
            roadmap=False,
            controle_horas=True,
            documentacao=True,
            controle_financeiro=True,
            git_deploys=False,
            agentes_skills=False,
            workflows_automacoes=False,
        ),
        politica_carga_horaria=PoliticaCargaHoraria.RESTRITIVA,
        alertas=PoliticaAlertasPrazo(
            ativo=True,
            dias_antecedencia=15,
            alerta_prazo_proximo=True,
            alerta_prazo_vencido=False,
        ),
        visibilidade=PoliticaVisibilidadeListagem(
            status_padrao=(StatusProjeto.EM_ANDAMENTO,),
        ),
        arquivamento=PoliticaArquivamento(
            ativo=True,
            dias_apos_conclusao=60,
            dias_apos_cancelamento=45,
            dias_inatividade=120,
        ),
    )

    salvo = await repo.salvar(cfg)
    assert salvo.politica_carga_horaria == PoliticaCargaHoraria.RESTRITIVA

    recarregado = await repo.obter_ou_criar_padrao(espaco.id)
    assert recarregado.padroes.tipo == TipoProjeto.MARKETING
    assert recarregado.padroes.ciclo_vida == CicloVidaProjeto.PRAZO_DEFINIDO
    assert recarregado.politica_carga_horaria == PoliticaCargaHoraria.RESTRITIVA
    assert recarregado.alertas.dias_antecedencia == 15
    assert recarregado.alertas.alerta_prazo_vencido is False
    assert recarregado.visibilidade.status_padrao == (StatusProjeto.EM_ANDAMENTO,)
    assert recarregado.arquivamento.ativo is True
    assert recarregado.arquivamento.dias_apos_conclusao == 60


@pytest.mark.asyncio
async def test_calcular_horas_alocadas_projetos_ativos(
    db_config_engine: tuple[str, AsyncEngine],
) -> None:
    _, engine = db_config_engine
    session_factory = criar_session_factory(engine)
    repo_cfg = RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy(session_factory)
    repo_proj = RepositorioDeProjetosSQLAlchemy(session_factory)

    usr, espaco = await _criar_usuario_e_espaco(session_factory)

    # Inicialmente vazio
    soma_0, sem_meta_0 = await repo_cfg.calcular_horas_alocadas_projetos_ativos(espaco.id)
    assert soma_0 == Decimal("0.0")
    assert sem_meta_0 == 0

    # 1. Projeto continuo ativo com meta 15h
    p1 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usr.id,
        nome=NomeDoProjeto("Continuo 1"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        metodologia=MetodologiaProjeto.KANBAN,
        prioridade=PrioridadeProjeto.ALTA,
        data_inicio=date(2026, 1, 1),
        meta_semanal_horas=MetaSemanalProjeto(Decimal("15.0")),
    )
    await repo_proj.criar_com_configuracao(p1)

    # 2. Projeto continuo ativo com meta 10h
    p2 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usr.id,
        nome=NomeDoProjeto("Continuo 2"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        metodologia=MetodologiaProjeto.KANBAN,
        prioridade=PrioridadeProjeto.NORMAL,
        data_inicio=date(2026, 1, 1),
        meta_semanal_horas=MetaSemanalProjeto(Decimal("10.0")),
    )
    await repo_proj.criar_com_configuracao(p2)

    # 3. Projeto continuo ativo sem meta semanal
    p3 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usr.id,
        nome=NomeDoProjeto("Continuo Sem Meta"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        metodologia=MetodologiaProjeto.KANBAN,
        prioridade=PrioridadeProjeto.BAIXA,
        data_inicio=date(2026, 1, 1),
        meta_semanal_horas=None,
    )
    await repo_proj.criar_com_configuracao(p3)

    # 4. Projeto continuo concluido com 20h (NAO deve contar)
    p4_base = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usr.id,
        nome=NomeDoProjeto("Continuo Concluido"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.EVOLUCAO_CONTINUA,
        metodologia=MetodologiaProjeto.KANBAN,
        prioridade=PrioridadeProjeto.BAIXA,
        data_inicio=date(2026, 1, 1),
        meta_semanal_horas=MetaSemanalProjeto(Decimal("20.0")),
    )
    p4 = dataclasses.replace(p4_base, status=StatusProjeto.CONCLUIDO)
    await repo_proj.criar_com_configuracao(p4)

    # 5. Projeto prazo definido ativo com estimativa (NAO deve contar pois nao eh continuo)
    p5 = Projeto.criar(
        espaco_id=espaco.id,
        criado_por_usuario_id=usr.id,
        nome=NomeDoProjeto("Prazo Definido"),
        tipo=TipoProjeto.DESENVOLVIMENTO_SOFTWARE,
        ciclo_vida=CicloVidaProjeto.PRAZO_DEFINIDO,
        metodologia=MetodologiaProjeto.SCRUM,
        prioridade=PrioridadeProjeto.URGENTE,
        data_inicio=date(2026, 1, 1),
        estimativa_horas=EstimativaHoras(Decimal("30.0")),
    )
    await repo_proj.criar_com_configuracao(p5)

    soma, sem_meta = await repo_cfg.calcular_horas_alocadas_projetos_ativos(espaco.id)
    assert soma == Decimal("25.0")
    assert sem_meta == 1


@pytest.mark.asyncio
async def test_leitor_espaco_retorna_meta_semanal(
    db_config_engine: tuple[str, AsyncEngine],
) -> None:
    _, engine = db_config_engine
    session_factory = criar_session_factory(engine)
    leitor = LeitorDeEspacoSQLAlchemy(session_factory)

    usr, espaco = await _criar_usuario_e_espaco(session_factory)

    resumo = await leitor.obter_espaco_do_usuario(espaco.id, usr.id)
    assert resumo is not None
    assert resumo.id == espaco.id
    assert resumo.usuario_id == usr.id
    assert resumo.tipo == "trabalho"
    assert resumo.meta_semanal == 30

    # Espaco de outro usuario -> None
    outro = await leitor.obter_espaco_do_usuario(espaco.id, uuid4())
    assert outro is None
