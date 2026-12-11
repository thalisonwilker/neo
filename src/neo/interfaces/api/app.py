"""Fabrica da aplicacao FastAPI do Neo."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from neo.application.identidade import Contas
from neo.domain.epicos import RepositorioDeEpicos
from neo.domain.identidade import EnviadorDeEmail, RepositorioDeUsuarios
from neo.domain.projetos import (
    LeitorDeEspacoParaProjetos,
    RepositorioDeConfiguracaoProjetosEspaco,
    RepositorioDeProjetos,
)
from neo.domain.reunioes import RepositorioDeReunioes
from neo.domain.tarefas import (
    LeitorDeProjetosParaTarefas,
    RepositorioDeTarefas,
)
from neo.infrastructure.api_settings import ApiSettings, obter_api_settings
from neo.infrastructure.db import (
    LeitorDeEspacoSQLAlchemy,
    LeitorDeProjetosOrcamentosSQLAlchemy,
    LeitorDeProjetosSQLAlchemy,
    RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy,
    RepositorioDeEpicosSQLAlchemy,
    RepositorioDeOrcamentosSQLAlchemy,
    RepositorioDeProjetosSQLAlchemy,
    RepositorioDeReunioesSQLAlchemy,
    RepositorioDeSessoesSQLAlchemy,
    RepositorioDeTarefasSQLAlchemy,
    RepositorioDeTentativasSQLAlchemy,
    RepositorioDeTokensDeContaSQLAlchemy,
    RepositorioDeUsuariosSQLAlchemy,
    criar_engine,
    criar_session_factory,
    verificar_conexao_banco,
)
from neo.infrastructure.email import EnviadorDeEmailSMTP
from neo.infrastructure.senha import HasherArgon2
from neo.interfaces.api.auth_routes import router_auth
from neo.interfaces.api.error_handlers import registrar_error_handlers
from neo.interfaces.api.middleware import ObservabilidadeMiddleware, OrigemMiddleware
from neo.interfaces.api.routes import router_raiz, router_v1


def create_app(
    settings: ApiSettings | None = None,
    *,
    enviador_de_email: EnviadorDeEmail | None = None,
    repo_usuarios: RepositorioDeUsuarios | None = None,
    repo_projetos: RepositorioDeProjetos | None = None,
    repo_configuracao_projetos: RepositorioDeConfiguracaoProjetosEspaco | None = None,
    leitor_espaco_projetos: LeitorDeEspacoParaProjetos | None = None,
    repo_tarefas: RepositorioDeTarefas | None = None,
    leitor_projetos_tarefas: LeitorDeProjetosParaTarefas | None = None,
    repo_epicos: RepositorioDeEpicos | None = None,
    repo_reunioes: RepositorioDeReunioes | None = None,
    health_check: Callable[[], Awaitable[bool]] | None = None,
) -> FastAPI:
    """Constroi a instancia FastAPI com checagem de origem, observabilidade, erros e rotas v1."""
    cfg = settings or obter_api_settings()

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
        engine = None
        precisa_projetos_db = (
            (repo_projetos is None and not hasattr(fastapi_app.state, "repo_projetos"))
            or (
                repo_configuracao_projetos is None
                and not hasattr(fastapi_app.state, "repo_configuracao_projetos")
            )
            or (
                leitor_espaco_projetos is None
                and not hasattr(fastapi_app.state, "leitor_espaco_projetos")
            )
        )
        if repo_usuarios is None or health_check is None or precisa_projetos_db:
            engine = criar_engine(cfg.neo_database_url)
            session_factory = criar_session_factory(engine)
            if repo_usuarios is None:
                fastapi_app.state.repo_usuarios = RepositorioDeUsuariosSQLAlchemy(session_factory)
            if repo_projetos is None and not hasattr(fastapi_app.state, "repo_projetos"):
                fastapi_app.state.repo_projetos = RepositorioDeProjetosSQLAlchemy(session_factory)
            if repo_configuracao_projetos is None and not hasattr(
                fastapi_app.state, "repo_configuracao_projetos"
            ):
                fastapi_app.state.repo_configuracao_projetos = (
                    RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy(session_factory)
                )
            if leitor_espaco_projetos is None and not hasattr(
                fastapi_app.state, "leitor_espaco_projetos"
            ):
                fastapi_app.state.leitor_espaco_projetos = LeitorDeEspacoSQLAlchemy(session_factory)
            if repo_tarefas is None and not hasattr(fastapi_app.state, "repo_tarefas"):
                fastapi_app.state.repo_tarefas = RepositorioDeTarefasSQLAlchemy(session_factory)
            if leitor_projetos_tarefas is None and not hasattr(
                fastapi_app.state, "leitor_projetos_tarefas"
            ):
                fastapi_app.state.leitor_projetos_tarefas = LeitorDeProjetosSQLAlchemy(
                    session_factory
                )
            if repo_epicos is None and not hasattr(fastapi_app.state, "repo_epicos"):
                fastapi_app.state.repo_epicos = RepositorioDeEpicosSQLAlchemy(session_factory)
            if repo_reunioes is None and not hasattr(fastapi_app.state, "repo_reunioes"):
                fastapi_app.state.repo_reunioes = RepositorioDeReunioesSQLAlchemy(session_factory)
            if not hasattr(fastapi_app.state, "repo_orcamentos"):
                fastapi_app.state.repo_orcamentos = RepositorioDeOrcamentosSQLAlchemy(
                    session_factory
                )
                fastapi_app.state.leitor_projetos_orcamentos = LeitorDeProjetosOrcamentosSQLAlchemy(
                    session_factory
                )
            if health_check is None:
                fastapi_app.state.health_check = lambda: verificar_conexao_banco(engine)

        if not hasattr(fastapi_app.state, "contas"):
            if engine is None:
                engine = criar_engine(cfg.neo_database_url)
            _montar_contas(fastapi_app, criar_session_factory(engine))

        try:
            yield
        finally:
            if engine is not None:
                await engine.dispose()

    fastapi_app = FastAPI(
        title="Neo API",
        version="0.1.0",
        description="API REST do Neo para identidade, espacos e painel de projetos.",
        lifespan=lifespan,
    )
    fastapi_app.state.metricas_recusas = {"401": 0, "403": 0}

    def _montar_contas(app_: FastAPI, session_factory: async_sessionmaker[AsyncSession]) -> None:
        app_.state.contas = Contas(
            usuarios=app_.state.repo_usuarios,
            sessoes=RepositorioDeSessoesSQLAlchemy(session_factory),
            tokens=RepositorioDeTokensDeContaSQLAlchemy(session_factory),
            tentativas=RepositorioDeTentativasSQLAlchemy(session_factory),
            hasher=HasherArgon2(),
            email=enviador_de_email or EnviadorDeEmailSMTP(cfg),
            url_do_painel=cfg.painel_url,
        )

    fastapi_app.state.cookie_secure = cfg.neo_cookie_secure
    if repo_usuarios is not None:
        fastapi_app.state.repo_usuarios = repo_usuarios
        if isinstance(repo_usuarios, RepositorioDeUsuariosSQLAlchemy):
            sf = repo_usuarios._session_factory
            _montar_contas(fastapi_app, sf)
            if repo_projetos is None:
                fastapi_app.state.repo_projetos = RepositorioDeProjetosSQLAlchemy(sf)
            if repo_configuracao_projetos is None:
                fastapi_app.state.repo_configuracao_projetos = (
                    RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy(sf)
                )
            if leitor_espaco_projetos is None:
                fastapi_app.state.leitor_espaco_projetos = LeitorDeEspacoSQLAlchemy(sf)
            if repo_tarefas is None:
                fastapi_app.state.repo_tarefas = RepositorioDeTarefasSQLAlchemy(sf)
            if leitor_projetos_tarefas is None:
                fastapi_app.state.leitor_projetos_tarefas = LeitorDeProjetosSQLAlchemy(sf)
            if repo_epicos is None:
                fastapi_app.state.repo_epicos = RepositorioDeEpicosSQLAlchemy(sf)
            if repo_reunioes is None:
                fastapi_app.state.repo_reunioes = RepositorioDeReunioesSQLAlchemy(sf)
            fastapi_app.state.repo_orcamentos = RepositorioDeOrcamentosSQLAlchemy(sf)
            fastapi_app.state.leitor_projetos_orcamentos = LeitorDeProjetosOrcamentosSQLAlchemy(sf)
    if repo_projetos is not None:
        fastapi_app.state.repo_projetos = repo_projetos
    if repo_configuracao_projetos is not None:
        fastapi_app.state.repo_configuracao_projetos = repo_configuracao_projetos
    if leitor_espaco_projetos is not None:
        fastapi_app.state.leitor_espaco_projetos = leitor_espaco_projetos
    if repo_tarefas is not None:
        fastapi_app.state.repo_tarefas = repo_tarefas
    if leitor_projetos_tarefas is not None:
        fastapi_app.state.leitor_projetos_tarefas = leitor_projetos_tarefas
    if repo_epicos is not None:
        fastapi_app.state.repo_epicos = repo_epicos
    if repo_reunioes is not None:
        fastapi_app.state.repo_reunioes = repo_reunioes
    if health_check is not None:
        fastapi_app.state.health_check = health_check

    # A observabilidade fica por fora, para registrar tambem as recusas de origem.
    fastapi_app.add_middleware(OrigemMiddleware, origem_permitida=cfg.painel_url)
    fastapi_app.add_middleware(ObservabilidadeMiddleware)
    registrar_error_handlers(fastapi_app)
    fastapi_app.include_router(router_raiz)
    fastapi_app.include_router(router_auth)
    fastapi_app.include_router(router_v1)
    return fastapi_app


app = create_app()
