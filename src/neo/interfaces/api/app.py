"""Fabrica da aplicacao FastAPI do Neo."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from neo.domain.epicos import RepositorioDeEpicos
from neo.domain.identidade import (
    LeitorDeEmailExterno,
    RepositorioDeListaDePermissao,
    RepositorioDeUsuarios,
    VerificadorDeToken,
)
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
from neo.infrastructure.clerk import LeitorDeEmailClerk, VerificadorDeTokenClerk
from neo.infrastructure.db import (
    LeitorDeEspacoSQLAlchemy,
    LeitorDeProjetosOrcamentosSQLAlchemy,
    LeitorDeProjetosSQLAlchemy,
    RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy,
    RepositorioDeEpicosSQLAlchemy,
    RepositorioDeListaDePermissaoSQLAlchemy,
    RepositorioDeOrcamentosSQLAlchemy,
    RepositorioDeProjetosSQLAlchemy,
    RepositorioDeReunioesSQLAlchemy,
    RepositorioDeTarefasSQLAlchemy,
    RepositorioDeUsuariosSQLAlchemy,
    criar_engine,
    criar_session_factory,
    verificar_conexao_banco,
)
from neo.interfaces.api.error_handlers import registrar_error_handlers
from neo.interfaces.api.middleware import ObservabilidadeMiddleware
from neo.interfaces.api.routes import router_raiz, router_v1


def create_app(
    settings: ApiSettings | None = None,
    *,
    verificador_de_token: VerificadorDeToken | None = None,
    leitor_de_email: LeitorDeEmailExterno | None = None,
    repo_usuarios: RepositorioDeUsuarios | None = None,
    repo_lista_permissao: RepositorioDeListaDePermissao | None = None,
    repo_projetos: RepositorioDeProjetos | None = None,
    repo_configuracao_projetos: RepositorioDeConfiguracaoProjetosEspaco | None = None,
    leitor_espaco_projetos: LeitorDeEspacoParaProjetos | None = None,
    repo_tarefas: RepositorioDeTarefas | None = None,
    leitor_projetos_tarefas: LeitorDeProjetosParaTarefas | None = None,
    repo_epicos: RepositorioDeEpicos | None = None,
    repo_reunioes: RepositorioDeReunioes | None = None,
    health_check: Callable[[], Awaitable[bool]] | None = None,
) -> FastAPI:
    """Constroi a instancia FastAPI com CORS, observabilidade, erros e rotas v1."""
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
        if (
            repo_usuarios is None
            or repo_lista_permissao is None
            or health_check is None
            or precisa_projetos_db
        ):
            engine = criar_engine(cfg.neo_database_url)
            session_factory = criar_session_factory(engine)
            if repo_usuarios is None:
                fastapi_app.state.repo_usuarios = RepositorioDeUsuariosSQLAlchemy(session_factory)
            if repo_lista_permissao is None:
                fastapi_app.state.repo_lista_permissao = RepositorioDeListaDePermissaoSQLAlchemy(
                    session_factory
                )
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

        if verificador_de_token is None:
            fastapi_app.state.verificador_de_token = VerificadorDeTokenClerk(
                jwks_url=cfg.clerk_jwks_url,
                issuer=cfg.clerk_issuer,
                authorized_parties=cfg.clerk_authorized_parties,
            )
        if leitor_de_email is None:
            fastapi_app.state.leitor_de_email = LeitorDeEmailClerk(
                secret_key=cfg.clerk_secret_key,
                base_url=cfg.clerk_api_base_url,
            )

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
    if verificador_de_token is not None:
        fastapi_app.state.verificador_de_token = verificador_de_token
    if leitor_de_email is not None:
        fastapi_app.state.leitor_de_email = leitor_de_email
    if repo_usuarios is not None:
        fastapi_app.state.repo_usuarios = repo_usuarios
        if isinstance(repo_usuarios, RepositorioDeUsuariosSQLAlchemy):
            sf = repo_usuarios._session_factory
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
    if repo_lista_permissao is not None:
        fastapi_app.state.repo_lista_permissao = repo_lista_permissao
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

    fastapi_app.add_middleware(ObservabilidadeMiddleware)
    fastapi_app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )
    registrar_error_handlers(fastapi_app)
    fastapi_app.include_router(router_raiz)
    fastapi_app.include_router(router_v1)
    return fastapi_app


app = create_app()
