"""Schemas Pydantic de entrada e saida da API Neo v1."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StrictBool, StrictInt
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


class CriarTarefaRequest(BaseModel):
    """Payload de requisicao para criacao de Tarefa (0047)."""

    projeto_id: UUID | None = None
    titulo: str = Field(min_length=1, max_length=150)
    descricao: str | None = Field(default=None, max_length=5000)
    prioridade: str = "normal"
    status: str = "pendente"
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: float | None = Field(default=None, ge=0.0, le=9999.99)
    epico_id: UUID | None = None


class EditarTarefaRequest(BaseModel):
    """Payload de requisicao para edicao cadastral de Tarefa (0047)."""

    titulo: str = Field(min_length=1, max_length=150)
    descricao: str | None = Field(default=None, max_length=5000)
    prioridade: str = "normal"
    status: str = "pendente"
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: float | None = Field(default=None, ge=0.0, le=9999.99)
    epico_id: UUID | None = None


class AlterarStatusTarefaRequest(BaseModel):
    """Payload para transicao rapida/inline de status da Tarefa (0047)."""

    status: str


class TransferirTarefaRequest(BaseModel):
    """Payload para transferencia de projeto da Tarefa (0047)."""

    novo_projeto_id: UUID


class ProjetoElegivelResponse(BaseModel):
    """Projeto que aceita novas tarefas (0049)."""

    id: UUID
    nome: str
    status: str
    recurso_tarefas_habilitado: bool


class IndicadoresTarefasResponse(BaseModel):
    """Indicadores consolidados de tarefas e percentual de conclusao (0047)."""

    total: int
    pendentes: int
    em_andamento: int
    bloqueadas: int
    concluidas: int
    canceladas: int
    atrasadas: int
    percentual_conclusao: float


class TarefaResponse(BaseModel):
    """Contrato serializado da Tarefa para a API REST (0047)."""

    id: UUID
    projeto_id: UUID | None = None
    criado_por_usuario_id: UUID
    titulo: str
    descricao: str | None
    status: str
    prioridade: str
    data_inicio: date | None
    prazo_final: date | None
    estimativa_horas: float | None
    concluido_em: datetime | None
    criado_em: datetime
    atualizado_em: datetime
    atrasada: bool
    nome_projeto: str | None = None
    epico_id: UUID | None = None
    nome_epico: str | None = None


class ListaTarefasResponse(BaseModel):
    """Envelope paginado de Tarefas com contadores essenciais (0047)."""

    itens: list[TarefaResponse]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
    indicadores: IndicadoresTarefasResponse


class CriarEpicoRequest(BaseModel):
    """Payload para criacao de Epico (0048)."""

    projeto_id: UUID
    titulo: str = Field(min_length=1, max_length=150)
    descricao: str | None = Field(default=None, max_length=5000)
    status: str = "planejamento"
    data_inicio: date | None = None
    data_alvo: date | None = None


class EditarEpicoRequest(BaseModel):
    """Payload para edicao de Epico (0048)."""

    titulo: str | None = Field(default=None, min_length=1, max_length=150)
    descricao: str | None = Field(default=None, max_length=5000)
    status: str | None = None
    data_inicio: date | None = None
    data_alvo: date | None = None


class AlterarStatusEpicoRequest(BaseModel):
    """Payload para alteracao de status de Epico (0048)."""

    status: str


class EpicoResponse(BaseModel):
    """Contrato serializado de Epico para a API REST (0048)."""

    id: UUID
    projeto_id: UUID
    titulo: str
    descricao: str | None
    status: str
    data_inicio: date | None
    data_alvo: date | None
    percentual_conclusao: float
    total_tarefas: int
    tarefas_concluidas: int
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None


class CriarReuniaoRequest(BaseModel):
    """Payload para agendamento de Reuniao (0048)."""

    titulo: str = Field(min_length=1, max_length=150)
    data_inicio: datetime
    data_fim: datetime | None = None
    projeto_id: UUID | None = None
    link_url: str | None = Field(default=None, max_length=2048)
    pauta: str | None = Field(default=None, max_length=5000)
    status: str = "agendada"


class EditarReuniaoRequest(BaseModel):
    """Payload para edicao de Reuniao (0048)."""

    titulo: str | None = Field(default=None, min_length=1, max_length=150)
    data_inicio: datetime | None = None
    data_fim: datetime | None = None
    projeto_id: UUID | None = None
    link_url: str | None = Field(default=None, max_length=2048)
    pauta: str | None = Field(default=None, max_length=5000)
    status: str | None = None


class AlterarStatusReuniaoRequest(BaseModel):
    """Payload para alteracao de status de Reuniao (0048)."""

    status: str


class ReuniaoResponse(BaseModel):
    """Contrato serializado de Reuniao para a API REST (0048)."""

    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    titulo: str
    data_inicio: datetime
    data_fim: datetime
    link_url: str | None
    pauta: str | None
    status: str
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None


class PrazosConsolidadosResponse(BaseModel):
    """Consolidacao temporal de prazos do Espaco Trabalho (0048)."""

    atrasadas: list[TarefaResponse]
    vencem_hoje: list[TarefaResponse]
    esta_semana: list[TarefaResponse]
    proximos_30_dias: list[TarefaResponse]
    total_com_prazo: int
    total_atrasadas: int
    total_hoje: int
    total_semana: int


# --- Orcamentos (0050): valores em centavos de BRL ---------------------------------------------


class LancamentoRequest(BaseModel):
    """Payload de criacao ou substituicao de Lancamento (0050)."""

    tipo: str
    valor_centavos: StrictInt
    data: date
    descricao: str
    projeto_id: UUID | None = None


class LancamentoResponse(BaseModel):
    """Contrato serializado do Lancamento (0050)."""

    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    nome_projeto: str | None
    tipo: str
    valor_centavos: int
    data: date
    descricao: str
    criado_em: datetime
    atualizado_em: datetime


class ListaLancamentosResponse(BaseModel):
    """Envelope paginado de Lancamentos com totais do filtro (0050)."""

    itens: list[LancamentoResponse]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
    total_receitas_centavos: int
    total_despesas_centavos: int


class TotaisOrcamentoResponse(BaseModel):
    """Receitas, despesas e saldo em centavos (0050)."""

    receitas_centavos: int
    despesas_centavos: int
    saldo_centavos: int


class LinhaProjetoOrcamentoResponse(BaseModel):
    """Situacao orcamentaria de um Projeto (0050)."""

    projeto_id: UUID | None
    nome: str
    status: str | None
    mes: TotaisOrcamentoResponse
    acumulado: TotaisOrcamentoResponse
    planejado_centavos: int | None
    percentual_consumido: float | None


class PontoEvolucaoResponse(BaseModel):
    """Totais de um mes (0050)."""

    mes: str
    receitas_centavos: int
    despesas_centavos: int
    saldo_centavos: int


class ResumoOrcamentoResponse(BaseModel):
    """Resumo consolidado do orcamento do Espaco (0050)."""

    mes: str
    no_mes: TotaisOrcamentoResponse
    acumulado: TotaisOrcamentoResponse
    por_projeto: list[LinhaProjetoOrcamentoResponse]
    evolucao: list[PontoEvolucaoResponse]


class DefinirTetoRequest(BaseModel):
    """Define (valor) ou remove (null) o teto planejado do Projeto (0050)."""

    valor_planejado_centavos: StrictInt | None


class TetoProjetoResponse(BaseModel):
    """Teto planejado vigente do Projeto (0050)."""

    projeto_id: UUID
    valor_planejado_centavos: int | None
