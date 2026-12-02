"""Caso de uso: criar um Projeto dentro de um Espaco Trabalho autorizado (0044)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    TIPOS_ESPACO_COM_PROJETOS,
    ChaveIdempotencia,
    ChaveIdempotenciaConflitanteError,
    CicloVidaProjeto,
    DescricaoDoProjeto,
    EspacoNaoEncontradoError,
    EstimativaHoras,
    LeitorDeEspacoParaProjetos,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PoliticaCargaHoraria,
    PrioridadeProjeto,
    Projeto,
    RepositorioDeConfiguracaoProjetosEspaco,
    RepositorioDeProjetos,
    SobrecargaDeCargaHorariaRestritivaError,
    TipoEspacoNaoSuportadoError,
    TipoProjeto,
)

logger = logging.getLogger("neo.application.projetos")


@dataclass(frozen=True)
class EntradaCriarProjeto:
    """Dados brutos de entrada para criacao de um Projeto."""

    espaco_id: UUID
    nome: str
    descricao: str | None = None
    objetivo: str | None = None
    tipo: str = TipoProjeto.DESENVOLVIMENTO_SOFTWARE.value
    ciclo_vida: str | None = None
    prioridade: str = PrioridadeProjeto.NORMAL.value
    metodologia: str = MetodologiaProjeto.KANBAN.value
    data_inicio: date | None = None
    prazo_final: date | None = None
    estimativa_horas: Decimal | int | float | str | None = None
    meta_semanal_horas: Decimal | int | float | str | None = None
    configuracao: dict[str, bool] | None = None
    chave_idempotencia: str | None = None


class CriarProjeto:
    """Cria Projeto + ConfiguracaoDeProjeto de forma transacional e idempotente."""

    def __init__(
        self,
        projetos: RepositorioDeProjetos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_ou_criar: ObterOuCriarUsuario,
        repo_configuracao: RepositorioDeConfiguracaoProjetosEspaco | None = None,
    ) -> None:
        self._projetos = projetos
        self._leitor_espaco = leitor_espaco
        self._obter_ou_criar = obter_ou_criar
        self._repo_configuracao = repo_configuracao

    async def executar(
        self,
        identidade: IdentidadeExterna,
        entrada: EntradaCriarProjeto,
    ) -> tuple[Projeto, bool]:
        """Valida autorizacao e regras de dominio, tratando idempotencia por chave e hash."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(
            entrada.espaco_id,
            usuario.id,
        )
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if espaco.tipo not in TIPOS_ESPACO_COM_PROJETOS:
            raise TipoEspacoNaoSuportadoError()

        nome = NomeDoProjeto(entrada.nome)
        descricao = DescricaoDoProjeto.parse_opcional(entrada.descricao)
        objetivo = ObjetivoDoProjeto.parse_opcional(entrada.objetivo)
        tipo = TipoProjeto.parse(entrada.tipo)
        ciclo_vida = (
            CicloVidaProjeto.parse(entrada.ciclo_vida)
            if entrada.ciclo_vida is not None
            else CicloVidaProjeto.sugerido_para(tipo)
        )
        prioridade = PrioridadeProjeto.parse(entrada.prioridade)
        metodologia = MetodologiaProjeto.parse(entrada.metodologia)
        estimativa = (
            EstimativaHoras(Decimal(str(entrada.estimativa_horas)))
            if entrada.estimativa_horas is not None
            and not isinstance(entrada.estimativa_horas, bool)
            else (
                EstimativaHoras(entrada.estimativa_horas)  # type: ignore[arg-type]
                if isinstance(entrada.estimativa_horas, bool)
                else None
            )
        )
        meta_semanal = (
            MetaSemanalProjeto(Decimal(str(entrada.meta_semanal_horas)))
            if entrada.meta_semanal_horas is not None
            and not isinstance(entrada.meta_semanal_horas, bool)
            else (
                MetaSemanalProjeto(entrada.meta_semanal_horas)  # type: ignore[arg-type]
                if isinstance(entrada.meta_semanal_horas, bool)
                else None
            )
        )
        chave = (
            ChaveIdempotencia(entrada.chave_idempotencia)
            if entrada.chave_idempotencia is not None
            else None
        )

        projeto = Projeto.criar(
            espaco_id=espaco.id,
            criado_por_usuario_id=usuario.id,
            nome=nome,
            descricao=descricao,
            objetivo=objetivo,
            tipo=tipo,
            ciclo_vida=ciclo_vida,
            prioridade=prioridade,
            metodologia=metodologia,
            data_inicio=entrada.data_inicio,
            prazo_final=entrada.prazo_final,
            estimativa_horas=estimativa,
            meta_semanal_horas=meta_semanal,
            configuracao_flags=entrada.configuracao,
            chave_idempotencia=chave,
        )

        if chave is not None:
            existente = await self._projetos.buscar_por_chave_idempotencia(espaco.id, chave)
            if existente is not None:
                if existente.hash_idempotencia == projeto.hash_idempotencia:
                    return existente, False
                raise ChaveIdempotenciaConflitanteError()

        if (
            self._repo_configuracao is not None
            and ciclo_vida is CicloVidaProjeto.EVOLUCAO_CONTINUA
            and meta_semanal is not None
        ):
            config_espaco = await self._repo_configuracao.obter_ou_criar_padrao(espaco.id)
            if config_espaco.politica_carga_horaria == PoliticaCargaHoraria.RESTRITIVA:
                (
                    horas_alocadas,
                    _,
                ) = await self._repo_configuracao.calcular_horas_alocadas_projetos_ativos(espaco.id)
                meta_espaco = Decimal(str(espaco.meta_semanal or 30))
                if horas_alocadas + meta_semanal.valor > meta_espaco:
                    raise SobrecargaDeCargaHorariaRestritivaError(
                        f"A meta semanal solicitada ({meta_semanal.valor}h) excede o limite disponível "
                        f"({meta_espaco - horas_alocadas}h) do Espaço Trabalho na política restritiva."
                    )

        salvo, criado = await self._projetos.criar_com_configuracao(projeto)
        if criado:
            # Observabilidade sem nome, descricao, objetivo ou e-mail do usuario.
            logger.info(
                "evento=ProjetoCriado usuario_id=%s espaco_id=%s projeto_id=%s tipo=%s ciclo_vida=%s",
                usuario.id,
                espaco.id,
                salvo.id,
                salvo.tipo.value,
                salvo.ciclo_vida.value,
            )
        return salvo, criado
