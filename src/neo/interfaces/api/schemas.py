"""Schemas Pydantic de entrada e saida da API Neo v1."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, StrictBool, StrictInt
from pydantic_core import PydanticCustomError

from neo.domain.identidade import Espaco, Usuario
from neo.domain.projetos import ConfiguracaoDeProjeto, Projeto


def _rejeitar_booleano(valor: object) -> object:
    if isinstance(valor, bool):
        raise PydanticCustomError("valor_numerico_invalido", "Valor numérico inválido.")
    return valor


HorasInput = Annotated[Decimal | None, BeforeValidator(_rejeitar_booleano)]


class EspacoResponse(BaseModel):
    """Representacao serializada de um Espaco do Usuario."""

    id: UUID
    nome: str
    tipo: str
    criado_em: datetime
    meta_semanal: int
    agentes_sugeridos: bool
    projetos_ativos: int = 0


class UsuarioResponse(BaseModel):
    """Representacao serializada do Usuario e seus Espacos."""

    id: UUID
    email: str
    nome_exibicao: str | None
    primeiro_acesso_concluido: bool
    espacos: list[EspacoResponse]


class EspacoInput(BaseModel):
    """Entrada para criacao do primeiro Espaco."""

    model_config = ConfigDict(extra="ignore")

    nome: str
    tipo: str


class PrimeiroAcessoRequest(BaseModel):
    """Payload de conclusao do Primeiro acesso (campos extras ignorados)."""

    model_config = ConfigDict(extra="ignore")

    nome_exibicao: str
    espaco: EspacoInput


class CriarEspacoRequest(BaseModel):
    """Payload de `POST /v1/espacos` (0040); campos extras ignorados.

    `meta_semanal` e estrita: decimais, texto e booleanos viram 422 no campo `meta_semanal`.
    """

    model_config = ConfigDict(extra="ignore")

    nome: str
    tipo: str
    meta_semanal: StrictInt | None = None
    agentes_sugeridos: StrictBool = False


class HealthResponse(BaseModel):
    """Resposta da rota de saude `/health`."""

    status: str
    db: str


def espaco_para_response(espaco: Espaco) -> EspacoResponse:
    """Converte a entidade Espaco em schema de resposta da API."""
    return EspacoResponse(
        id=espaco.id,
        nome=espaco.nome.valor,
        tipo=espaco.tipo.value,
        criado_em=espaco.criado_em,
        meta_semanal=espaco.meta_semanal.valor,
        agentes_sugeridos=espaco.agentes_sugeridos,
        projetos_ativos=espaco.projetos_ativos,
    )


def usuario_para_response(usuario: Usuario) -> UsuarioResponse:
    """Converte agregado Usuario do dominio em schema de resposta da API."""
    return UsuarioResponse(
        id=usuario.id,
        email=usuario.email.valor,
        nome_exibicao=usuario.nome_exibicao.valor if usuario.nome_exibicao else None,
        primeiro_acesso_concluido=usuario.primeiro_acesso_concluido,
        espacos=[espaco_para_response(e) for e in usuario.espacos],
    )


class ConfiguracaoProjetoRequest(BaseModel):
    """Preferencias modulares opcionais enviadas na criacao do Projeto (0044)."""

    model_config = ConfigDict(extra="ignore")

    tarefas: StrictBool = True
    epicos: StrictBool = True
    roadmap: StrictBool = True
    controle_horas: StrictBool = True
    documentacao: StrictBool = True
    controle_financeiro: StrictBool = False
    git_deploys: StrictBool = False
    agentes_skills: StrictBool = False
    workflows_automacoes: StrictBool = False


class CriarProjetoRequest(BaseModel):
    """Payload de `POST /v1/espacos/{espaco_id}/projetos` (0044)."""

    model_config = ConfigDict(extra="ignore")

    nome: str
    descricao: str | None = None
    objetivo: str | None = None
    tipo: str = "desenvolvimento_software"
    ciclo_vida: str | None = None
    prioridade: str = "normal"
    metodologia: str = "kanban"
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: HorasInput = None
    meta_semanal_horas: HorasInput = None
    configuracao: ConfiguracaoProjetoRequest | None = None


class ConfiguracaoProjetoResponse(BaseModel):
    """Resposta serializada da configuracao modular 1:1 de um Projeto."""

    projeto_id: UUID
    tarefas: bool
    epicos: bool
    roadmap: bool
    controle_horas: bool
    documentacao: bool
    controle_financeiro: bool
    git_deploys: bool
    agentes_skills: bool
    workflows_automacoes: bool
    criado_em: datetime
    atualizado_em: datetime


class ProjetoResponse(BaseModel):
    """Resposta serializada de um Projeto e suas preferencias modulares."""

    id: UUID
    espaco_id: UUID
    criado_por_usuario_id: UUID
    nome: str
    descricao: str | None
    objetivo: str | None
    tipo: str
    ciclo_vida: str
    status: str
    prioridade: str
    metodologia: str
    data_inicio: date | None
    prazo_final: date | None
    data_encerramento: datetime | None
    estimativa_horas: float | None
    meta_semanal_horas: float | None
    criado_em: datetime
    atualizado_em: datetime
    configuracao: ConfiguracaoProjetoResponse


def configuracao_para_response(
    configuracao: ConfiguracaoDeProjeto,
) -> ConfiguracaoProjetoResponse:
    """Converte ConfiguracaoDeProjeto em schema HTTP."""
    return ConfiguracaoProjetoResponse(
        projeto_id=configuracao.projeto_id,
        tarefas=configuracao.tarefas,
        epicos=configuracao.epicos,
        roadmap=configuracao.roadmap,
        controle_horas=configuracao.controle_horas,
        documentacao=configuracao.documentacao,
        controle_financeiro=configuracao.controle_financeiro,
        git_deploys=configuracao.git_deploys,
        agentes_skills=configuracao.agentes_skills,
        workflows_automacoes=configuracao.workflows_automacoes,
        criado_em=configuracao.criado_em,
        atualizado_em=configuracao.atualizado_em,
    )


def projeto_para_response(projeto: Projeto) -> ProjetoResponse:
    """Converte agregado Projeto do dominio em schema de resposta da API."""
    return ProjetoResponse(
        id=projeto.id,
        espaco_id=projeto.espaco_id,
        criado_por_usuario_id=projeto.criado_por_usuario_id,
        nome=projeto.nome.valor,
        descricao=projeto.descricao.valor if projeto.descricao else None,
        objetivo=projeto.objetivo.valor if projeto.objetivo else None,
        tipo=projeto.tipo.value,
        ciclo_vida=projeto.ciclo_vida.value,
        status=projeto.status.value,
        prioridade=projeto.prioridade.value,
        metodologia=projeto.metodologia.value,
        data_inicio=projeto.data_inicio,
        prazo_final=projeto.prazo_final,
        data_encerramento=projeto.data_encerramento,
        estimativa_horas=(
            float(projeto.estimativa_horas.valor) if projeto.estimativa_horas else None
        ),
        meta_semanal_horas=(
            float(projeto.meta_semanal_horas.valor) if projeto.meta_semanal_horas else None
        ),
        criado_em=projeto.criado_em,
        atualizado_em=projeto.atualizado_em,
        configuracao=configuracao_para_response(projeto.configuracao),
    )


class ListaProjetosResponse(BaseModel):
    """Envelope paginado de Projetos com contadores essenciais (0045)."""

    itens: list[ProjetoResponse]
    total_geral: int
    total_filtrado: int
    total_ativos: int
    pagina: int
    tamanho_pagina: int
    total_paginas: int


class PadroesNovosProjetosSchema(BaseModel):
    """Padroes para criacao de novos projetos no espaco (0046)."""

    tipo: str = "desenvolvimento_software"
    ciclo_vida: str = "evolucao_continua"
    metodologia: str = "kanban"
    prioridade: str = "normal"


class RecursosModularesPadraoSchema(BaseModel):
    """Recursos modulares ativados por padrao para novos projetos (0046)."""

    tarefas: bool = True
    epicos: bool = True
    roadmap: bool = True
    controle_horas: bool = True
    documentacao: bool = True
    controle_financeiro: bool = False
    git_deploys: bool = False
    agentes_skills: bool = False
    workflows_automacoes: bool = False


class PoliticaAlertasPrazoSchema(BaseModel):
    """Parametros de alertas de prazo para projetos de prazo definido (0046)."""

    ativo: bool = True
    dias_antecedencia: int = 7
    alerta_prazo_proximo: bool = True
    alerta_prazo_vencido: bool = True


class PoliticaVisibilidadeListagemSchema(BaseModel):
    """Status padrao selecionados inicialmente na listagem (0046)."""

    status_padrao: list[str] = ["planejamento", "em_andamento", "pausado"]


class PoliticaArquivamentoSchema(BaseModel):
    """Parametros de arquivamento de projetos (0046)."""

    ativo: bool = False
    dias_apos_conclusao: int | None = 30
    dias_apos_cancelamento: int | None = 30
    dias_inatividade: int | None = 90


class BalancoCargaHorariaResponse(BaseModel):
    """Indicadores de utilizacao e capacidade de carga horaria semanal (0046)."""

    meta_semanal_espaco: float
    horas_alocadas_projetos: float
    horas_disponiveis: float
    percentual_comprometimento: float
    em_sobrecarga: bool
    projetos_continuos_sem_meta: int
    politica: str


class ConfiguracaoModuloProjetosResponse(BaseModel):
    """Configuracao global do modulo de Projetos de um Espaco Trabalho (0046)."""

    espaco_id: UUID
    padroes: PadroesNovosProjetosSchema
    recursos_padrao: RecursosModularesPadraoSchema
    politica_carga_horaria: str
    alertas: PoliticaAlertasPrazoSchema
    visibilidade: PoliticaVisibilidadeListagemSchema
    arquivamento: PoliticaArquivamentoSchema
    balanco_carga_horaria: BalancoCargaHorariaResponse
    criado_em: datetime
    atualizado_em: datetime


class AtualizarConfiguracaoModuloProjetosRequest(BaseModel):
    """Payload de atualizacao das preferencias de Projetos do Espaco (0046)."""

    padroes: PadroesNovosProjetosSchema
    recursos_padrao: RecursosModularesPadraoSchema
    politica_carga_horaria: str
    alertas: PoliticaAlertasPrazoSchema
    visibilidade: PoliticaVisibilidadeListagemSchema
    arquivamento: PoliticaArquivamentoSchema


def configuracao_modulo_para_response(
    config: Any,
    balanco: Any,
) -> ConfiguracaoModuloProjetosResponse:
    """Converte entidades de dominio de configuracao e balanço em schema HTTP."""
    return ConfiguracaoModuloProjetosResponse(
        espaco_id=config.espaco_id,
        padroes=PadroesNovosProjetosSchema(
            tipo=config.padroes.tipo.value,
            ciclo_vida=config.padroes.ciclo_vida.value,
            metodologia=config.padroes.metodologia.value,
            prioridade=config.padroes.prioridade.value,
        ),
        recursos_padrao=RecursosModularesPadraoSchema(
            tarefas=config.recursos_padrao.tarefas,
            epicos=config.recursos_padrao.epicos,
            roadmap=config.recursos_padrao.roadmap,
            controle_horas=config.recursos_padrao.controle_horas,
            documentacao=config.recursos_padrao.documentacao,
            controle_financeiro=config.recursos_padrao.controle_financeiro,
            git_deploys=config.recursos_padrao.git_deploys,
            agentes_skills=config.recursos_padrao.agentes_skills,
            workflows_automacoes=config.recursos_padrao.workflows_automacoes,
        ),
        politica_carga_horaria=config.politica_carga_horaria.value,
        alertas=PoliticaAlertasPrazoSchema(
            ativo=config.alertas.ativo,
            dias_antecedencia=config.alertas.dias_antecedencia,
            alerta_prazo_proximo=config.alertas.alerta_prazo_proximo,
            alerta_prazo_vencido=config.alertas.alerta_prazo_vencido,
        ),
        visibilidade=PoliticaVisibilidadeListagemSchema(
            status_padrao=[s.value for s in config.visibilidade.status_padrao],
        ),
        arquivamento=PoliticaArquivamentoSchema(
            ativo=config.arquivamento.ativo,
            dias_apos_conclusao=config.arquivamento.dias_apos_conclusao,
            dias_apos_cancelamento=config.arquivamento.dias_apos_cancelamento,
            dias_inatividade=config.arquivamento.dias_inatividade,
        ),
        balanco_carga_horaria=BalancoCargaHorariaResponse(
            meta_semanal_espaco=float(balanco.meta_semanal_espaco),
            horas_alocadas_projetos=float(balanco.horas_alocadas_projetos),
            horas_disponiveis=float(balanco.horas_disponiveis),
            percentual_comprometimento=float(balanco.percentual_comprometimento),
            em_sobrecarga=balanco.em_sobrecarga,
            projetos_continuos_sem_meta=balanco.projetos_continuos_sem_meta,
            politica=balanco.politica.value,
        ),
        criado_em=config.criado_em,
        atualizado_em=config.atualizado_em,
    )
