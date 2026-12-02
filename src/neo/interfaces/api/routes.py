"""Rotas HTTP da API Neo (/health e /v1/*)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date
from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from neo.application.epicos import (
    AlterarStatusEpico,
    CriarEpico,
    CriarEpicoDTO,
    EditarEpico,
    EditarEpicoDTO,
    EpicoDTO,
    ExcluirEpico,
    ListarEpicos,
    ObterEpico,
)
from neo.application.identidade import ConcluirPrimeiroAcesso, CriarEspaco, ObterOuCriarUsuario
from neo.application.orcamentos import (
    CriarLancamento,
    DefinirTetoProjeto,
    EditarLancamento,
    EntradaLancamento,
    EntradaListarLancamentos,
    ExcluirLancamento,
    LinhaProjeto,
    ListarLancamentos,
    ObterResumoOrcamento,
    Totais,
)
from neo.application.prazos import ObterPrazosConsolidados
from neo.application.projetos import (
    AtualizarConfiguracaoProjetosEspaco,
    CriarProjeto,
    EntradaAtualizarConfiguracaoProjetos,
    EntradaCriarProjeto,
    ListarProjetos,
    ObterConfiguracaoProjetosEspaco,
    ObterProjeto,
)
from neo.application.reunioes import (
    AlterarStatusReuniao,
    CriarReuniao,
    CriarReuniaoDTO,
    EditarReuniao,
    EditarReuniaoDTO,
    ExcluirReuniao,
    ListarReunioes,
    ObterReuniao,
    ReuniaoDTO,
)
from neo.application.tarefas import (
    AlterarStatusTarefa,
    CriarTarefa,
    EditarTarefa,
    EntradaAlterarStatusTarefa,
    EntradaCriarTarefa,
    EntradaEditarTarefa,
    EntradaListarTarefas,
    EntradaTransferirTarefa,
    ExcluirTarefa,
    ListarProjetosElegiveis,
    ListarTarefas,
    ObterIndicadoresTarefas,
    ObterTarefa,
    RespostaTarefa,
    TransferirTarefa,
)
from neo.domain.epicos import RepositorioDeEpicos, StatusEpico
from neo.domain.identidade import (
    IdentidadeExterna,
    LeitorDeEmailExterno,
    PrimeiroAcessoPendenteError,
    RepositorioDeListaDePermissao,
    RepositorioDeUsuarios,
)
from neo.domain.orcamentos import (
    Lancamento,
    LancamentoNaoEncontradoError,
    LeitorDeProjetosParaOrcamentos,
    RepositorioDeOrcamentos,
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
    ProjetoNaoEncontradoError,
    RecursosModularesPadrao,
    RepositorioDeConfiguracaoProjetosEspaco,
    RepositorioDeProjetos,
    StatusProjeto,
    TipoProjeto,
)
from neo.domain.reunioes import RepositorioDeReunioes, StatusReuniao
from neo.domain.tarefas import (
    IndicadoresTarefas,
    LeitorDeProjetosParaTarefas,
    RepositorioDeTarefas,
    Tarefa,
    TarefaNaoEncontradaError,
    hoje_oficial,
)
from neo.interfaces.api.deps import obter_identidade_autenticada
from neo.interfaces.api.schemas import (
    AlterarStatusEpicoRequest,
    AlterarStatusReuniaoRequest,
    AlterarStatusTarefaRequest,
    AtualizarConfiguracaoModuloProjetosRequest,
    ConfiguracaoModuloProjetosResponse,
    ConfiguracaoProjetoResponse,
    CriarEpicoRequest,
    CriarEspacoRequest,
    CriarProjetoRequest,
    CriarReuniaoRequest,
    CriarTarefaRequest,
    DefinirTetoRequest,
    EditarEpicoRequest,
    EditarReuniaoRequest,
    EditarTarefaRequest,
    EpicoResponse,
    EspacoResponse,
    HealthResponse,
    IndicadoresTarefasResponse,
    LancamentoRequest,
    LancamentoResponse,
    LinhaProjetoOrcamentoResponse,
    ListaLancamentosResponse,
    ListaProjetosResponse,
    ListaTarefasResponse,
    PontoEvolucaoResponse,
    PrazosConsolidadosResponse,
    PrimeiroAcessoRequest,
    ProjetoElegivelResponse,
    ProjetoResponse,
    ResumoOrcamentoResponse,
    ReuniaoResponse,
    TarefaResponse,
    TetoProjetoResponse,
    TotaisOrcamentoResponse,
    TransferirTarefaRequest,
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


def _parse_tarefa_uuid(tarefa_id: str) -> UUID:
    parsed = _tentar_parse_uuid(tarefa_id)
    if parsed is None:
        raise TarefaNaoEncontradaError()
    return parsed


def _parse_projeto_uuid(projeto_id: str) -> UUID:
    parsed = _tentar_parse_uuid(projeto_id)
    if parsed is None:
        raise ProjetoNaoEncontradoError()
    return parsed


def _tarefa_para_response(
    tarefa: Tarefa | RespostaTarefa, data_referencia: date | None = None
) -> TarefaResponse:
    if isinstance(tarefa, RespostaTarefa):
        return TarefaResponse(
            id=tarefa.id,
            projeto_id=tarefa.projeto_id,
            criado_por_usuario_id=tarefa.criado_por_usuario_id,
            titulo=tarefa.titulo,
            descricao=tarefa.descricao,
            status=tarefa.status,
            prioridade=tarefa.prioridade,
            data_inicio=tarefa.data_inicio,
            prazo_final=tarefa.prazo_final,
            estimativa_horas=(
                float(tarefa.estimativa_horas) if tarefa.estimativa_horas is not None else None
            ),
            concluido_em=tarefa.concluido_em,
            criado_em=tarefa.criado_em,
            atualizado_em=tarefa.atualizado_em,
            atrasada=tarefa.atrasada,
            nome_projeto=tarefa.nome_projeto,
            epico_id=tarefa.epico_id,
            nome_epico=tarefa.nome_epico,
        )
    return TarefaResponse(
        id=tarefa.id,
        projeto_id=tarefa.projeto_id,
        criado_por_usuario_id=tarefa.criado_por_usuario_id,
        titulo=tarefa.titulo,
        descricao=tarefa.descricao,
        status=tarefa.status.value,
        prioridade=tarefa.prioridade.value,
        data_inicio=tarefa.data_inicio,
        prazo_final=tarefa.prazo_final,
        estimativa_horas=(
            float(tarefa.estimativa_horas) if tarefa.estimativa_horas is not None else None
        ),
        concluido_em=tarefa.concluido_em,
        criado_em=tarefa.criado_em,
        atualizado_em=tarefa.atualizado_em,
        atrasada=tarefa.esta_atrasada(data_referencia),
        nome_projeto=tarefa.nome_projeto,
        epico_id=getattr(tarefa, "epico_id", None),
        nome_epico=getattr(tarefa, "nome_epico", None),
    )


def _indicadores_para_response(ind: IndicadoresTarefas) -> IndicadoresTarefasResponse:
    return IndicadoresTarefasResponse(
        total=ind.total,
        pendentes=ind.pendentes,
        em_andamento=ind.em_andamento,
        bloqueadas=ind.bloqueadas,
        concluidas=ind.concluidas,
        canceladas=ind.canceladas,
        atrasadas=ind.atrasadas,
        percentual_conclusao=ind.percentual_conclusao,
    )


@router_v1.post(
    "/espacos/{espaco_id}/tarefas",
    response_model=TarefaResponse,
    status_code=201,
    responses={200: {"model": TarefaResponse}, 201: {"model": TarefaResponse}},
    tags=["Tarefas"],
)
async def criar_tarefa(
    request: Request,
    espaco_id: str,
    body: CriarTarefaRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> JSONResponse:
    """Cria uma Tarefa vinculada a um Projeto elegivel (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    caso_de_uso = CriarTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    tarefa, criada = await caso_de_uso.executar(
        identidade,
        EntradaCriarTarefa(
            espaco_id=espaco_uuid,
            projeto_id=body.projeto_id,
            titulo=body.titulo,
            descricao=body.descricao,
            prioridade=body.prioridade,
            status=body.status,
            data_inicio=body.data_inicio,
            prazo_final=body.prazo_final,
            estimativa_horas=body.estimativa_horas,
            epico_id=body.epico_id,
            chave_idempotencia=idempotency_key,
        ),
    )
    payload = _tarefa_para_response(tarefa, hoje_oficial()).model_dump(mode="json")
    return JSONResponse(status_code=201 if criada else 200, content=payload)


@router_v1.get(
    "/espacos/{espaco_id}/tarefas",
    response_model=ListaTarefasResponse,
    tags=["Tarefas"],
)
async def listar_tarefas(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    projeto_id: Annotated[str | None, Query()] = None,
    busca: Annotated[str | None, Query(max_length=150)] = None,
    status: Annotated[str | None, Query()] = None,
    prioridade: Annotated[str | None, Query()] = None,
    ordenar_por: Annotated[str | None, Query()] = None,
    ordem: Annotated[str | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ListaTarefasResponse:
    """Lista tarefas do Espaco consolidadas na Home com filtros e ordenacao deterministica (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    proj_uuid = _parse_projeto_uuid(projeto_id) if projeto_id is not None else None

    caso_de_uso = ListarTarefas(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    resultado = await caso_de_uso.executar(
        identidade,
        EntradaListarTarefas(
            espaco_id=espaco_uuid,
            projeto_id=proj_uuid,
            busca=busca,
            status=status,
            prioridade=prioridade,
            ordenar_por=ordenar_por,
            ordem=ordem,
            pagina=pagina,
            tamanho_pagina=tamanho_pagina,
        ),
    )
    return ListaTarefasResponse(
        itens=[_tarefa_para_response(t) for t in resultado.itens],
        total=resultado.total,
        pagina=resultado.pagina,
        tamanho_pagina=resultado.tamanho_pagina,
        paginas=resultado.paginas,
        indicadores=_indicadores_para_response(resultado.indicadores),
    )


@router_v1.get(
    "/espacos/{espaco_id}/projetos/{projeto_id}/tarefas",
    response_model=ListaTarefasResponse,
    tags=["Tarefas"],
)
async def listar_tarefas_por_projeto(
    request: Request,
    espaco_id: str,
    projeto_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    busca: Annotated[str | None, Query(max_length=150)] = None,
    status: Annotated[str | None, Query()] = None,
    prioridade: Annotated[str | None, Query()] = None,
    ordenar_por: Annotated[str | None, Query()] = None,
    ordem: Annotated[str | None, Query()] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ListaTarefasResponse:
    """Lista tarefas pertencentes a um Projeto especifico (0047)."""
    return await listar_tarefas(
        request=request,
        espaco_id=espaco_id,
        identidade=identidade,
        projeto_id=projeto_id,
        busca=busca,
        status=status,
        prioridade=prioridade,
        ordenar_por=ordenar_por,
        ordem=ordem,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )


@router_v1.get(
    "/espacos/{espaco_id}/tarefas/indicadores",
    response_model=IndicadoresTarefasResponse,
    tags=["Tarefas"],
)
async def obter_indicadores_tarefas_espaco(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> IndicadoresTarefasResponse:
    """Recupera indicadores consolidados de tarefas do Espaco Trabalho (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    caso_de_uso = ObterIndicadoresTarefas(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    ind = await caso_de_uso.executar(identidade, espaco_uuid, projeto_id=None)
    return _indicadores_para_response(ind)


@router_v1.get(
    "/espacos/{espaco_id}/projetos/{projeto_id}/tarefas/indicadores",
    response_model=IndicadoresTarefasResponse,
    tags=["Tarefas"],
)
async def obter_indicadores_tarefas_projeto(
    request: Request,
    espaco_id: str,
    projeto_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> IndicadoresTarefasResponse:
    """Recupera indicadores de tarefas pertencentes a um Projeto especifico (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    proj_uuid = _parse_projeto_uuid(projeto_id)
    caso_de_uso = ObterIndicadoresTarefas(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    ind = await caso_de_uso.executar(identidade, espaco_uuid, projeto_id=proj_uuid)
    return _indicadores_para_response(ind)


@router_v1.get(
    "/espacos/{espaco_id}/tarefas/projetos-elegiveis",
    response_model=list[ProjetoElegivelResponse],
    tags=["Tarefas"],
)
async def listar_projetos_elegiveis_para_tarefas(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> list[ProjetoElegivelResponse]:
    """Lista projetos do Espaco que aceitam novas tarefas; vazio em Estudos/Hobbies (0049)."""
    caso_de_uso = ListarProjetosElegiveis(
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    projetos = await caso_de_uso.executar(identidade, _parse_espaco_uuid(espaco_id))
    return [
        ProjetoElegivelResponse(
            id=p.id,
            nome=p.nome,
            status=p.status,
            recurso_tarefas_habilitado=p.recurso_tarefas_habilitado,
        )
        for p in projetos
    ]


@router_v1.get(
    "/espacos/{espaco_id}/tarefas/{tarefa_id}",
    response_model=TarefaResponse,
    tags=["Tarefas"],
)
async def obter_tarefa(
    request: Request,
    espaco_id: str,
    tarefa_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> TarefaResponse:
    """Recupera detalhes de uma Tarefa especifica (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    tarefa_uuid = _parse_tarefa_uuid(tarefa_id)

    caso_de_uso = ObterTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    tarefa = await caso_de_uso.executar(identidade, espaco_uuid, tarefa_uuid)
    return _tarefa_para_response(tarefa)


@router_v1.put(
    "/espacos/{espaco_id}/tarefas/{tarefa_id}",
    response_model=TarefaResponse,
    tags=["Tarefas"],
)
async def editar_tarefa(
    request: Request,
    espaco_id: str,
    tarefa_id: str,
    body: EditarTarefaRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> TarefaResponse:
    """Edita dados cadastrais da Tarefa preservando concluido_em se o status for mantido (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    tarefa_uuid = _parse_tarefa_uuid(tarefa_id)

    caso_de_uso = EditarTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    tarefa = await caso_de_uso.executar(
        identidade,
        EntradaEditarTarefa(
            espaco_id=espaco_uuid,
            tarefa_id=tarefa_uuid,
            titulo=body.titulo,
            descricao=body.descricao,
            prioridade=body.prioridade,
            status=body.status,
            data_inicio=body.data_inicio,
            prazo_final=body.prazo_final,
            estimativa_horas=body.estimativa_horas,
            epico_id=body.epico_id,
        ),
    )
    return _tarefa_para_response(tarefa)


@router_v1.patch(
    "/espacos/{espaco_id}/tarefas/{tarefa_id}/status",
    response_model=TarefaResponse,
    tags=["Tarefas"],
)
async def alterar_status_tarefa(
    request: Request,
    espaco_id: str,
    tarefa_id: str,
    body: AlterarStatusTarefaRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> TarefaResponse:
    """Altera o status da Tarefa inline com gravacao/limpeza auditavel de concluido_em (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    tarefa_uuid = _parse_tarefa_uuid(tarefa_id)

    caso_de_uso = AlterarStatusTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    tarefa = await caso_de_uso.executar(
        identidade,
        EntradaAlterarStatusTarefa(
            espaco_id=espaco_uuid,
            tarefa_id=tarefa_uuid,
            status=body.status,
        ),
    )
    return _tarefa_para_response(tarefa)


@router_v1.patch(
    "/espacos/{espaco_id}/tarefas/{tarefa_id}/transferir",
    response_model=TarefaResponse,
    tags=["Tarefas"],
)
async def transferir_tarefa(
    request: Request,
    espaco_id: str,
    tarefa_id: str,
    body: TransferirTarefaRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> TarefaResponse:
    """Transfere uma Tarefa exclusivamente para outro Projeto elegivel do mesmo Espaco (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    tarefa_uuid = _parse_tarefa_uuid(tarefa_id)

    caso_de_uso = TransferirTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    tarefa = await caso_de_uso.executar(
        identidade,
        EntradaTransferirTarefa(
            espaco_id=espaco_uuid,
            tarefa_id=tarefa_uuid,
            novo_projeto_id=body.novo_projeto_id,
        ),
    )
    return _tarefa_para_response(tarefa)


@router_v1.delete(
    "/espacos/{espaco_id}/tarefas/{tarefa_id}",
    status_code=204,
    tags=["Tarefas"],
)
async def excluir_tarefa(
    request: Request,
    espaco_id: str,
    tarefa_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> JSONResponse:
    """Exclui permanentemente uma Tarefa apos confirmacao (0047)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    tarefa_uuid = _parse_tarefa_uuid(tarefa_id)

    caso_de_uso = ExcluirTarefa(
        tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas),
        leitor_espaco=cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        obter_ou_criar=_criar_caso_obter_usuario(request),
    )
    await caso_de_uso.executar(identidade, espaco_uuid, tarefa_uuid)
    return JSONResponse(status_code=204, content=None)


def _epico_para_response(epico: EpicoDTO) -> EpicoResponse:
    return EpicoResponse(
        id=epico.id,
        projeto_id=epico.projeto_id,
        titulo=epico.titulo,
        descricao=epico.descricao,
        status=epico.status,
        data_inicio=epico.data_inicio,
        data_alvo=epico.data_alvo,
        percentual_conclusao=epico.percentual_conclusao,
        total_tarefas=epico.total_tarefas,
        tarefas_concluidas=epico.tarefas_concluidas,
        criado_em=epico.criado_em,
        atualizado_em=epico.atualizado_em,
        nome_projeto=epico.nome_projeto,
    )


def _reuniao_para_response(reuniao: ReuniaoDTO) -> ReuniaoResponse:
    return ReuniaoResponse(
        id=reuniao.id,
        espaco_id=reuniao.espaco_id,
        projeto_id=reuniao.projeto_id,
        criado_por_usuario_id=reuniao.criado_por_usuario_id,
        titulo=reuniao.titulo,
        data_inicio=reuniao.data_inicio,
        data_fim=reuniao.data_fim,
        link_url=reuniao.link_url,
        pauta=reuniao.pauta,
        status=reuniao.status,
        criado_em=reuniao.criado_em,
        atualizado_em=reuniao.atualizado_em,
        nome_projeto=reuniao.nome_projeto,
    )


@router_v1.get(
    "/espacos/{espaco_id}/prazos",
    response_model=PrazosConsolidadosResponse,
    tags=["Prazos"],
)
async def obter_prazos_consolidados(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    projeto_id: Annotated[str | None, Query()] = None,
) -> PrazosConsolidadosResponse:
    """Recupera tarefas do Espaco agrupadas por urgência temporal (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    proj_uuid = UUID(projeto_id) if projeto_id else None

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()
    caso_de_uso = ObterPrazosConsolidados(
        repositorio_tarefas=cast(RepositorioDeTarefas, request.app.state.repo_tarefas)
    )
    res = await caso_de_uso.executar(espaco_uuid, projeto_id=proj_uuid)

    hoje = hoje_oficial()
    return PrazosConsolidadosResponse(
        atrasadas=[_tarefa_para_response(t, hoje) for t in res.atrasadas],
        vencem_hoje=[_tarefa_para_response(t, hoje) for t in res.vencem_hoje],
        esta_semana=[_tarefa_para_response(t, hoje) for t in res.esta_semana],
        proximos_30_dias=[_tarefa_para_response(t, hoje) for t in res.proximos_30_dias],
        total_com_prazo=res.total_com_prazo,
        total_atrasadas=res.total_atrasadas,
        total_hoje=res.total_hoje,
        total_semana=res.total_semana,
    )


@router_v1.post(
    "/espacos/{espaco_id}/epicos",
    response_model=EpicoResponse,
    status_code=201,
    tags=["Épicos"],
)
async def criar_epico(
    request: Request,
    espaco_id: str,
    body: CriarEpicoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> EpicoResponse:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = CriarEpico(
        repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    status_epico = StatusEpico(body.status.lower()) if body.status else StatusEpico.PLANEJAMENTO
    epico = await caso_de_uso.executar(
        espaco_uuid,
        CriarEpicoDTO(
            projeto_id=body.projeto_id,
            titulo=body.titulo,
            descricao=body.descricao,
            status=status_epico,
            data_inicio=body.data_inicio,
            data_alvo=body.data_alvo,
        ),
    )
    return _epico_para_response(epico)


@router_v1.get(
    "/espacos/{espaco_id}/epicos",
    response_model=list[EpicoResponse],
    tags=["Épicos"],
)
async def listar_epicos(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    projeto_id: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
) -> list[EpicoResponse]:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    proj_uuid = UUID(projeto_id) if projeto_id else None
    status_filtro = StatusEpico(status.lower()) if status else None

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = ListarEpicos(repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos))
    itens = await caso_de_uso.executar(espaco_uuid, projeto_id=proj_uuid, status=status_filtro)
    return [_epico_para_response(e) for e in itens]


@router_v1.get(
    "/espacos/{espaco_id}/epicos/{epico_id}",
    response_model=EpicoResponse,
    tags=["Épicos"],
)
async def obter_epico(
    request: Request,
    espaco_id: str,
    epico_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> EpicoResponse:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    epico_uuid = UUID(epico_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = ObterEpico(
        repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    epico = await caso_de_uso.executar(espaco_uuid, epico_uuid)
    return _epico_para_response(epico)


@router_v1.put(
    "/espacos/{espaco_id}/epicos/{epico_id}",
    response_model=EpicoResponse,
    tags=["Épicos"],
)
async def editar_epico(
    request: Request,
    espaco_id: str,
    epico_id: str,
    body: EditarEpicoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> EpicoResponse:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    epico_uuid = UUID(epico_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = EditarEpico(
        repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    status_epico = StatusEpico(body.status.lower()) if body.status else None
    epico = await caso_de_uso.executar(
        espaco_uuid,
        epico_uuid,
        EditarEpicoDTO(
            titulo=body.titulo,
            descricao=body.descricao,
            status=status_epico,
            data_inicio=body.data_inicio,
            data_alvo=body.data_alvo,
        ),
    )
    return _epico_para_response(epico)


@router_v1.patch(
    "/espacos/{espaco_id}/epicos/{epico_id}/status",
    response_model=EpicoResponse,
    tags=["Épicos"],
)
async def alterar_status_epico(
    request: Request,
    espaco_id: str,
    epico_id: str,
    body: AlterarStatusEpicoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> EpicoResponse:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    epico_uuid = UUID(epico_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = AlterarStatusEpico(
        repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    status_epico = StatusEpico(body.status.lower())
    epico = await caso_de_uso.executar(espaco_uuid, epico_uuid, status_epico)
    return _epico_para_response(epico)


@router_v1.delete(
    "/espacos/{espaco_id}/epicos/{epico_id}",
    status_code=204,
    tags=["Épicos"],
)
async def excluir_epico(
    request: Request,
    espaco_id: str,
    epico_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> JSONResponse:
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    epico_uuid = UUID(epico_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = ExcluirEpico(
        repositorio=cast(RepositorioDeEpicos, request.app.state.repo_epicos),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    await caso_de_uso.executar(espaco_uuid, epico_uuid)
    return JSONResponse(status_code=204, content=None)


def _parse_epico_uuid(epico_id: str) -> UUID:
    try:
        return UUID(epico_id)
    except (ValueError, AttributeError) as exc:
        raise RequestValidationError(
            [{"loc": ("path", "epico_id"), "msg": "UUID de épico inválido.", "type": "value_error"}]
        ) from exc


def _parse_reuniao_uuid(reuniao_id: str) -> UUID:
    try:
        return UUID(reuniao_id)
    except (ValueError, AttributeError) as exc:
        raise RequestValidationError(
            [
                {
                    "loc": ("path", "reuniao_id"),
                    "msg": "UUID de reunião inválido.",
                    "type": "value_error",
                }
            ]
        ) from exc


# ============================================================================
# Reuniões (0048)
# ============================================================================


@router_v1.post(
    "/espacos/{espaco_id}/reunioes",
    response_model=ReuniaoResponse,
    status_code=201,
    tags=["Reuniões"],
)
async def criar_reuniao(
    request: Request,
    espaco_id: str,
    body: CriarReuniaoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> JSONResponse:
    """Agenda uma nova Reunião no Espaço Trabalho (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = CriarReuniao(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    dto = await caso_de_uso.executar(
        espaco_uuid,
        usuario.id,
        CriarReuniaoDTO(
            titulo=body.titulo,
            data_inicio=body.data_inicio,
            data_fim=body.data_fim,
            projeto_id=body.projeto_id,
            link_url=body.link_url,
            pauta=body.pauta,
            status=StatusReuniao(body.status.lower()) if body.status else StatusReuniao.AGENDADA,
        ),
    )
    return JSONResponse(
        status_code=201, content=_reuniao_para_response(dto).model_dump(mode="json")
    )


@router_v1.get(
    "/espacos/{espaco_id}/reunioes",
    response_model=list[ReuniaoResponse],
    tags=["Reuniões"],
)
async def listar_reunioes(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    projeto_id: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
) -> list[ReuniaoResponse]:
    """Lista reuniões agendadas ou realizadas no Espaço (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    proj_uuid = UUID(projeto_id) if projeto_id else None
    st = StatusReuniao(status.lower()) if status else None

    caso_de_uso = ListarReunioes(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes)
    )
    reunioes = await caso_de_uso.executar(espaco_uuid, status=st, projeto_id=proj_uuid)
    return [_reuniao_para_response(r) for r in reunioes]


@router_v1.get(
    "/espacos/{espaco_id}/reunioes/{reuniao_id}",
    response_model=ReuniaoResponse,
    tags=["Reuniões"],
)
async def obter_reuniao(
    request: Request,
    espaco_id: str,
    reuniao_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ReuniaoResponse:
    """Recupera detalhes de uma Reunião específica (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    reuniao_uuid = _parse_reuniao_uuid(reuniao_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = ObterReuniao(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    reuniao = await caso_de_uso.executar(espaco_uuid, reuniao_uuid)
    return _reuniao_para_response(reuniao)


@router_v1.put(
    "/espacos/{espaco_id}/reunioes/{reuniao_id}",
    response_model=ReuniaoResponse,
    tags=["Reuniões"],
)
async def editar_reuniao(
    request: Request,
    espaco_id: str,
    reuniao_id: str,
    body: EditarReuniaoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ReuniaoResponse:
    """Edita dados cadastrais de uma Reunião (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    reuniao_uuid = _parse_reuniao_uuid(reuniao_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = EditarReuniao(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    st = StatusReuniao(body.status.lower()) if body.status else None
    reuniao = await caso_de_uso.executar(
        espaco_uuid,
        reuniao_uuid,
        EditarReuniaoDTO(
            titulo=body.titulo,
            projeto_id=body.projeto_id,
            data_inicio=body.data_inicio,
            data_fim=body.data_fim,
            link_url=body.link_url,
            pauta=body.pauta,
            status=st,
        ),
    )
    return _reuniao_para_response(reuniao)


@router_v1.patch(
    "/espacos/{espaco_id}/reunioes/{reuniao_id}/status",
    response_model=ReuniaoResponse,
    tags=["Reuniões"],
)
async def alterar_status_reuniao(
    request: Request,
    espaco_id: str,
    reuniao_id: str,
    body: AlterarStatusReuniaoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> ReuniaoResponse:
    """Altera o status de uma Reunião (marcar realizada, cancelar ou reabrir) (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    reuniao_uuid = _parse_reuniao_uuid(reuniao_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = AlterarStatusReuniao(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes),
        leitor_projetos=cast(
            LeitorDeProjetosParaTarefas, request.app.state.leitor_projetos_tarefas
        ),
    )
    reuniao = await caso_de_uso.executar(
        espaco_uuid, reuniao_uuid, StatusReuniao(body.status.lower())
    )
    return _reuniao_para_response(reuniao)


@router_v1.delete(
    "/espacos/{espaco_id}/reunioes/{reuniao_id}",
    status_code=204,
    tags=["Reuniões"],
)
async def excluir_reuniao(
    request: Request,
    espaco_id: str,
    reuniao_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> JSONResponse:
    """Exclui permanentemente uma Reunião (0048)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    reuniao_uuid = _parse_reuniao_uuid(reuniao_id)

    obter_ou_criar = _criar_caso_obter_usuario(request)
    usuario = await obter_ou_criar.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()

    leitor_espaco = cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos)
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_uuid, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()

    caso_de_uso = ExcluirReuniao(
        repositorio=cast(RepositorioDeReunioes, request.app.state.repo_reunioes)
    )
    await caso_de_uso.executar(espaco_uuid, reuniao_uuid)
    return JSONResponse(status_code=204, content=None)


# --- Orcamentos (0050) --------------------------------------------------------------------------


def _casos_orcamento(request: Request) -> dict[str, Any]:
    return {
        "repositorio": cast(RepositorioDeOrcamentos, request.app.state.repo_orcamentos),
        "leitor_espaco": cast(LeitorDeEspacoParaProjetos, request.app.state.leitor_espaco_projetos),
        "leitor_projetos": cast(
            LeitorDeProjetosParaOrcamentos, request.app.state.leitor_projetos_orcamentos
        ),
        "obter_ou_criar": _criar_caso_obter_usuario(request),
    }


def _lancamento_para_response(lancamento: Lancamento) -> LancamentoResponse:
    return LancamentoResponse(
        id=lancamento.id,
        espaco_id=lancamento.espaco_id,
        projeto_id=lancamento.projeto_id,
        nome_projeto=lancamento.nome_projeto,
        tipo=lancamento.tipo.value,
        valor_centavos=lancamento.valor_centavos,
        data=lancamento.data,
        descricao=lancamento.descricao,
        criado_em=lancamento.criado_em,
        atualizado_em=lancamento.atualizado_em,
    )


def _totais_para_response(totais: Totais) -> TotaisOrcamentoResponse:
    return TotaisOrcamentoResponse(
        receitas_centavos=totais.receitas_centavos,
        despesas_centavos=totais.despesas_centavos,
        saldo_centavos=totais.saldo_centavos,
    )


def _linha_para_response(linha: LinhaProjeto) -> LinhaProjetoOrcamentoResponse:
    return LinhaProjetoOrcamentoResponse(
        projeto_id=linha.projeto_id,
        nome=linha.nome,
        status=linha.status,
        mes=_totais_para_response(linha.mes),
        acumulado=_totais_para_response(linha.acumulado),
        planejado_centavos=linha.planejado_centavos,
        percentual_consumido=linha.percentual_consumido,
    )


def _entrada_lancamento(espaco_uuid: UUID, body: LancamentoRequest) -> EntradaLancamento:
    return EntradaLancamento(
        espaco_id=espaco_uuid,
        tipo=body.tipo,
        valor_centavos=body.valor_centavos,
        data=body.data,
        descricao=body.descricao,
        projeto_id=body.projeto_id,
    )


def _parse_lancamento_uuid(lancamento_id: str) -> UUID:
    parsed = _tentar_parse_uuid(lancamento_id)
    if parsed is None:
        raise LancamentoNaoEncontradoError()
    return parsed


@router_v1.post(
    "/espacos/{espaco_id}/lancamentos",
    response_model=LancamentoResponse,
    status_code=201,
    tags=["Orçamentos"],
)
async def criar_lancamento(
    request: Request,
    espaco_id: str,
    body: LancamentoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> LancamentoResponse:
    """Cria uma receita ou despesa no Espaco Trabalho (0050)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    lancamento = await CriarLancamento(**_casos_orcamento(request)).executar(
        identidade, _entrada_lancamento(espaco_uuid, body)
    )
    return _lancamento_para_response(lancamento)


@router_v1.get(
    "/espacos/{espaco_id}/lancamentos",
    response_model=ListaLancamentosResponse,
    tags=["Orçamentos"],
)
async def listar_lancamentos(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    tipo: Annotated[str | None, Query()] = None,
    projeto_id: Annotated[str | None, Query()] = None,
    mes: Annotated[str | None, Query()] = None,
    busca: Annotated[str | None, Query(max_length=200)] = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho_pagina: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ListaLancamentosResponse:
    """Lista lancamentos do Espaco com filtros, paginacao e totais (0050)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    projeto_uuid = _parse_projeto_uuid(projeto_id) if projeto_id else None
    lista = await ListarLancamentos(**_casos_orcamento(request)).executar(
        identidade,
        EntradaListarLancamentos(
            espaco_id=espaco_uuid,
            tipo=tipo,
            projeto_id=projeto_uuid,
            mes=mes,
            busca=busca,
            pagina=pagina,
            tamanho_pagina=tamanho_pagina,
        ),
    )
    return ListaLancamentosResponse(
        itens=[_lancamento_para_response(item) for item in lista.itens],
        total=lista.total,
        pagina=lista.pagina,
        tamanho_pagina=lista.tamanho_pagina,
        paginas=lista.paginas,
        total_receitas_centavos=lista.totais.receitas_centavos,
        total_despesas_centavos=lista.totais.despesas_centavos,
    )


@router_v1.put(
    "/espacos/{espaco_id}/lancamentos/{lancamento_id}",
    response_model=LancamentoResponse,
    tags=["Orçamentos"],
)
async def editar_lancamento(
    request: Request,
    espaco_id: str,
    lancamento_id: str,
    body: LancamentoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> LancamentoResponse:
    """Substitui os dados editaveis de um lancamento (0050)."""
    espaco_uuid = _parse_espaco_uuid(espaco_id)
    lancamento = await EditarLancamento(**_casos_orcamento(request)).executar(
        identidade, _parse_lancamento_uuid(lancamento_id), _entrada_lancamento(espaco_uuid, body)
    )
    return _lancamento_para_response(lancamento)


@router_v1.delete(
    "/espacos/{espaco_id}/lancamentos/{lancamento_id}",
    status_code=204,
    tags=["Orçamentos"],
)
async def excluir_lancamento(
    request: Request,
    espaco_id: str,
    lancamento_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> Response:
    """Exclui um lancamento (0050)."""
    await ExcluirLancamento(**_casos_orcamento(request)).executar(
        identidade, _parse_espaco_uuid(espaco_id), _parse_lancamento_uuid(lancamento_id)
    )
    return Response(status_code=204)


@router_v1.get(
    "/espacos/{espaco_id}/orcamento/resumo",
    response_model=ResumoOrcamentoResponse,
    tags=["Orçamentos"],
)
async def obter_resumo_orcamento(
    request: Request,
    espaco_id: str,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
    mes: Annotated[str | None, Query()] = None,
) -> ResumoOrcamentoResponse:
    """Resumo do mes, acumulado, por Projeto e evolucao de 6 meses (0050)."""
    resumo = await ObterResumoOrcamento(**_casos_orcamento(request)).executar(
        identidade, _parse_espaco_uuid(espaco_id), mes
    )
    return ResumoOrcamentoResponse(
        mes=str(resumo.mes),
        no_mes=_totais_para_response(resumo.no_mes),
        acumulado=_totais_para_response(resumo.acumulado),
        por_projeto=[_linha_para_response(linha) for linha in resumo.por_projeto],
        evolucao=[
            PontoEvolucaoResponse(
                mes=str(ponto.mes),
                receitas_centavos=ponto.totais.receitas_centavos,
                despesas_centavos=ponto.totais.despesas_centavos,
                saldo_centavos=ponto.totais.saldo_centavos,
            )
            for ponto in resumo.evolucao
        ],
    )


@router_v1.put(
    "/espacos/{espaco_id}/projetos/{projeto_id}/orcamento",
    response_model=TetoProjetoResponse,
    tags=["Orçamentos"],
)
async def definir_teto_projeto(
    request: Request,
    espaco_id: str,
    projeto_id: str,
    body: DefinirTetoRequest,
    identidade: Annotated[IdentidadeExterna, Depends(obter_identidade_autenticada)],
) -> TetoProjetoResponse:
    """Define ou remove o teto planejado do Projeto (0050)."""
    projeto_uuid = _parse_projeto_uuid(projeto_id)
    valor = await DefinirTetoProjeto(**_casos_orcamento(request)).executar(
        identidade, _parse_espaco_uuid(espaco_id), projeto_uuid, body.valor_planejado_centavos
    )
    return TetoProjetoResponse(projeto_id=projeto_uuid, valor_planejado_centavos=valor)
