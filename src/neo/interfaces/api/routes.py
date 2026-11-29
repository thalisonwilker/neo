"""Rotas HTTP da API Neo (/health e /v1/*)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse

from neo.application.identidade import ConcluirPrimeiroAcesso, CriarEspaco, ObterOuCriarUsuario
from neo.application.projetos import (
    AtualizarConfiguracaoProjetosEspaco,
    CriarProjeto,
    EntradaAtualizarConfiguracaoProjetos,
    EntradaCriarProjeto,
    ListarProjetos,
    ObterConfiguracaoProjetosEspaco,
    ObterProjeto,
)
from neo.domain.identidade import (
    IdentidadeExterna,
    LeitorDeEmailExterno,
    RepositorioDeListaDePermissao,
    RepositorioDeUsuarios,
)
from neo.domain.projetos import (
    CampoOrdenacaoProjeto,
    CicloVidaProjeto,
    CriteriosListagemProjetos,
    DirecaoOrdenacao,
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    MetodologiaProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    RecursosModularesPadrao,
    RepositorioDeConfiguracaoProjetosEspaco,
    RepositorioDeProjetos,
    StatusProjeto,
    TipoProjeto,
)
from neo.interfaces.api.deps import obter_identidade_autenticada
from neo.interfaces.api.schemas import (
    AtualizarConfiguracaoModuloProjetosRequest,
    ConfiguracaoModuloProjetosResponse,
    ConfiguracaoProjetoResponse,
    CriarEspacoRequest,
    CriarProjetoRequest,
    EspacoResponse,
    HealthResponse,
    ListaProjetosResponse,
    PrimeiroAcessoRequest,
    ProjetoResponse,
    UsuarioResponse,
    configuracao_modulo_para_response,
    configuracao_para_response,
    espaco_para_response,
    projeto_para_response,
    usuario_para_response,
)

router_raiz = APIRouter()
router_v1 = APIRouter(prefix="/v1")


def _criar_caso_obter_usuario(request: Request) -> ObterOuCriarUsuario:
    return ObterOuCriarUsuario(
        usuarios=cast(RepositorioDeUsuarios, request.app.state.repo_usuarios),
        lista_permissao=cast(
            RepositorioDeListaDePermissao,
            request.app.state.repo_lista_permissao,
        ),
        leitor_email=cast(LeitorDeEmailExterno, request.app.state.leitor_de_email),
    )


@router_raiz.get("/health", response_model=HealthResponse, tags=["Sistema"])
async def health(request: Request) -> JSONResponse:
    """Verifica saude basica da API e conectividade com o banco."""
    check = cast(Callable[[], Awaitable[bool]], request.app.state.health_check)
    db_ok = await check()
    if db_ok:
        return JSONResponse(status_code=200, content={"status": "ok", "db": "ok"})
    return JSONResponse(status_code=503, content={"status": "erro", "db": "erro"})


@router_v1.get("/me", response_model=UsuarioResponse, tags=["Identidade"])
async def obter_me(
    request: Request,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> UsuarioResponse:
    """Retorna o Usuario autenticado, criando-o no primeiro pedido autorizado."""
    caso_de_uso = _criar_caso_obter_usuario(request)
    usuario = await caso_de_uso.executar(identidade)
    return usuario_para_response(usuario)


@router_v1.post(
    "/primeiro-acesso",
    response_model=UsuarioResponse,
    status_code=201,
    tags=["Identidade"],
)
async def concluir_primeiro_acesso(
    request: Request,
    body: PrimeiroAcessoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> UsuarioResponse:
    """Conclui o Primeiro acesso definindo Nome de exibicao e criando o primeiro Espaco."""
    obter_ou_criar = _criar_caso_obter_usuario(request)
    caso_de_uso = ConcluirPrimeiroAcesso(
        usuarios=cast(RepositorioDeUsuarios, request.app.state.repo_usuarios),
        obter_ou_criar=obter_ou_criar,
    )
    usuario = await caso_de_uso.executar(
        identidade=identidade,
        nome_exibicao_bruto=body.nome_exibicao,
        nome_espaco_bruto=body.espaco.nome,
        tipo_espaco_bruto=body.espaco.tipo,
    )
    return usuario_para_response(usuario)


@router_v1.post(
    "/espacos",
    response_model=EspacoResponse,
    status_code=201,
    tags=["Identidade"],
)
async def criar_espaco(
    request: Request,
    body: CriarEspacoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> EspacoResponse:
    """Cria um novo Espaco do Usuario que ja concluiu o Primeiro acesso (0040)."""
    caso_de_uso = CriarEspaco(
        usuarios=cast(RepositorioDeUsuarios, request.app.state.repo_usuarios),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    espaco = await caso_de_uso.executar(
        identidade=identidade,
        nome_bruto=body.nome,
        tipo_bruto=body.tipo,
        meta_semanal_bruta=body.meta_semanal,
        agentes_sugeridos=body.agentes_sugeridos,
    )
    return espaco_para_response(espaco)


def _tentar_parse_uuid(bruto: str) -> UUID | None:
    try:
        return UUID(bruto)
    except ValueError:
        return None


def _parse_espaco_uuid(espaco_id: str) -> UUID:
    parsed = _tentar_parse_uuid(espaco_id)
    if parsed is None:
        raise EspacoNaoEncontradoError()
    return parsed


@router_v1.post(
    "/espacos/{espaco_id}/projetos",
    response_model=ProjetoResponse,
    status_code=201,
    responses={200: {"model": ProjetoResponse}, 201: {"model": ProjetoResponse}},
    tags=["Projetos"],
)
async def criar_projeto(
    request: Request,
    espaco_id: str,
    body: CriarProjetoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    """Cria Projeto e configuracao modular em Espaco Trabalho autorizado (0044)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    caso_de_uso = CriarProjeto(
        projetos=cast(RepositorioDeProjetos, request.app.state.repo_projetos),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
        repo_configuracao=cast(
            RepositorioDeConfiguracaoProjetosEspaco,
            getattr(request.app.state, "repo_configuracao_projetos", None),
        ),
    )
    config_dict = body.configuracao.model_dump() if body.configuracao is not None else None
    projeto, criado = await caso_de_uso.executar(
        identidade,
        EntradaCriarProjeto(
            espaco_id=espaco_uuid,
            nome=body.nome,
            descricao=body.descricao,
            objetivo=body.objetivo,
            tipo=body.tipo,
            ciclo_vida=body.ciclo_vida,
            prioridade=body.prioridade,
            metodologia=body.metodologia,
            data_inicio=body.data_inicio,
            prazo_final=body.prazo_final,
            estimativa_horas=body.estimativa_horas,
            meta_semanal_horas=body.meta_semanal_horas,
            configuracao=config_dict,
            chave_idempotencia=idempotency_key,
        ),
    )
    payload = projeto_para_response(projeto).model_dump(mode="json")
    return JSONResponse(status_code=201 if criado else 200, content=payload)


@router_v1.get(
    "/espacos/{espaco_id}/projetos",
    response_model=ListaProjetosResponse,
    tags=["Projetos"],
)
async def listar_projetos(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    busca: Annotated[str | None, Query(max_length=100)] = None,
    status: Annotated[str | None, Query()] = None,
    tipo: Annotated[str | None, Query()] = None,
    ordenar_por: Annotated[str | None, Query()] = None,
    ordem: Annotated[str | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ListaProjetosResponse:
    """Lista projetos do Espaco com filtros, ordenacao deterministica e contadores (0045)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    criterios = CriteriosListagemProjetos(
        busca=busca,
        status=StatusProjeto.parse(status) if status is not None else None,
        tipo=TipoProjeto.parse(tipo) if tipo is not None else None,
        ordenar_por=CampoOrdenacaoProjeto.parse(ordenar_por),
        ordem=DirecaoOrdenacao.parse(ordem),
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )
    caso_de_uso = ListarProjetos(
        projetos=cast(RepositorioDeProjetos, request.app.state.repo_projetos),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    resultado = await caso_de_uso.executar(
        identidade,
        espaco_id=espaco_uuid,
        criterios=criterios,
    )
    return ListaProjetosResponse(
        itens=[projeto_para_response(p) for p in resultado.itens],
        total_geral=resultado.total_geral,
        total_filtrado=resultado.total_filtrado,
        total_ativos=resultado.total_ativos,
        pagina=resultado.pagina,
        tamanho_pagina=resultado.tamanho_pagina,
        total_paginas=resultado.total_paginas,
    )


@router_v1.get(
    "/espacos/{espaco_id}/projetos/configuracoes",
    response_model=ConfiguracaoModuloProjetosResponse,
    tags=["Projetos"],
)
async def obter_configuracoes_modulo_projetos(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ConfiguracaoModuloProjetosResponse:
    """Recupera configuracao e balanço de carga horaria do modulo de Projetos (0046)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    caso_de_uso = ObterConfiguracaoProjetosEspaco(
        repo_configuracao=cast(
            RepositorioDeConfiguracaoProjetosEspaco, request.app.state.repo_configuracao_projetos
        ),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    config, balanco = await caso_de_uso.executar(identidade, espaco_uuid)
    return configuracao_modulo_para_response(config, balanco)


@router_v1.put(
    "/espacos/{espaco_id}/projetos/configuracoes",
    response_model=ConfiguracaoModuloProjetosResponse,
    tags=["Projetos"],
)
async def atualizar_configuracoes_modulo_projetos(
    request: Request,
    espaco_id: str,
    body: AtualizarConfiguracaoModuloProjetosRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ConfiguracaoModuloProjetosResponse:
    """Atualiza preferencias, politicas e padroes de Projetos no Espaco Trabalho (0046)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    caso_de_uso = AtualizarConfiguracaoProjetosEspaco(
        repo_configuracao=cast(
            RepositorioDeConfiguracaoProjetosEspaco, request.app.state.repo_configuracao_projetos
        ),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    p = body.padroes
    r = body.recursos_padrao
    a = body.alertas
    v = body.visibilidade
    arq = body.arquivamento

    status_padrao = tuple(StatusProjeto.parse(s) for s in v.status_padrao)

    entrada = EntradaAtualizarConfiguracaoProjetos(
        espaco_id=espaco_uuid,
        padroes=PadroesNovosProjetos(
            tipo=TipoProjeto.parse(p.tipo),
            ciclo_vida=CicloVidaProjeto.parse(p.ciclo_vida),
            metodologia=MetodologiaProjeto.parse(p.metodologia),
            prioridade=PrioridadeProjeto.parse(p.prioridade),
        ),
        recursos_padrao=RecursosModularesPadrao(
            tarefas=r.tarefas,
            epicos=r.epicos,
            roadmap=r.roadmap,
            controle_horas=r.controle_horas,
            documentacao=r.documentacao,
            controle_financeiro=r.controle_financeiro,
            git_deploys=r.git_deploys,
            agentes_skills=r.agentes_skills,
            workflows_automacoes=r.workflows_automacoes,
        ),
        politica_carga_horaria=PoliticaCargaHoraria.parse(body.politica_carga_horaria),
        alertas=PoliticaAlertasPrazo(
            ativo=a.ativo,
            dias_antecedencia=a.dias_antecedencia,
            alerta_prazo_proximo=a.alerta_prazo_proximo,
            alerta_prazo_vencido=a.alerta_prazo_vencido,
        ),
        visibilidade=PoliticaVisibilidadeListagem(
            status_padrao=status_padrao,
        ),
        arquivamento=PoliticaArquivamento(
            ativo=arq.ativo,
            dias_apos_conclusao=arq.dias_apos_conclusao,
            dias_apos_cancelamento=arq.dias_apos_cancelamento,
            dias_inatividade=arq.dias_inatividade,
        ),
    )
    config, balanco = await caso_de_uso.executar(identidade, entrada)
    return configuracao_modulo_para_response(config, balanco)


@router_v1.get(
    "/espacos/{espaco_id}/projetos/{projeto_id}",
    response_model=ProjetoResponse,
    tags=["Projetos"],
)
async def obter_projeto(
    request: Request,
    espaco_id: str,
    projeto_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ProjetoResponse:
    """Recupera um Projeto especifico dentro de um Espaco autorizado (0044)."""
    caso_de_uso = ObterProjeto(
        projetos=cast(RepositorioDeProjetos, request.app.state.repo_projetos),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    projeto = await caso_de_uso.executar(
        identidade,
        espaco_id=_parse_espaco_uuid(espaco_id),
        projeto_id=_tentar_parse_uuid(projeto_id),
    )
    return projeto_para_response(projeto)


@router_v1.get(
    "/espacos/{espaco_id}/projetos/{projeto_id}/configuracao",
    response_model=ConfiguracaoProjetoResponse,
    tags=["Projetos"],
)
async def obter_configuracao_projeto(
    request: Request,
    espaco_id: str,
    projeto_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ConfiguracaoProjetoResponse:
    """Recupera a configuracao modular 1:1 de um Projeto (0044)."""
    caso_de_uso = ObterProjeto(
        projetos=cast(RepositorioDeProjetos, request.app.state.repo_projetos),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    projeto = await caso_de_uso.executar(
        identidade,
        espaco_id=_parse_espaco_uuid(espaco_id),
        projeto_id=_tentar_parse_uuid(projeto_id),
    )
    return configuracao_para_response(projeto.configuracao)
