"""Caso de uso: atualizar configuracao do modulo Projetos no Espaco Trabalho (0046)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.projetos.obter_configuracao_projetos import calcular_balanco_carga_horaria
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    TIPOS_ESPACO_COM_PROJETOS,
    BalancoCargaHorariaEspaco,
    ConfiguracaoDeProjetosDoEspaco,
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    RecursosModularesPadrao,
    RepositorioDeConfiguracaoProjetosEspaco,
    TipoEspacoNaoSuportadoError,
)


@dataclass(frozen=True)
class EntradaAtualizarConfiguracaoProjetos:
    """Dados validados de atualizacao das preferencias de Projetos."""

    espaco_id: UUID
    padroes: PadroesNovosProjetos
    recursos_padrao: RecursosModularesPadrao
    politica_carga_horaria: PoliticaCargaHoraria
    alertas: PoliticaAlertasPrazo
    visibilidade: PoliticaVisibilidadeListagem
    arquivamento: PoliticaArquivamento


class AtualizarConfiguracaoProjetosEspaco:
    """Atualiza as politicas e padroes de Projetos para um Espaco Trabalho."""

    def __init__(
        self,
        repo_configuracao: RepositorioDeConfiguracaoProjetosEspaco,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._repo_configuracao = repo_configuracao
        self._leitor_espaco = leitor_espaco
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        entrada: EntradaAtualizarConfiguracaoProjetos,
    ) -> tuple[ConfiguracaoDeProjetosDoEspaco, BalancoCargaHorariaEspaco]:
        """Aplica atualizacao idempotente na configuracao sem alterar projetos existentes."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(entrada.espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if espaco.tipo not in TIPOS_ESPACO_COM_PROJETOS:
            raise TipoEspacoNaoSuportadoError()

        configuracao = await self._repo_configuracao.obter_ou_criar_padrao(entrada.espaco_id)
        configuracao.atualizar(
            padroes=entrada.padroes,
            recursos_padrao=entrada.recursos_padrao,
            politica_carga_horaria=entrada.politica_carga_horaria,
            alertas=entrada.alertas,
            visibilidade=entrada.visibilidade,
            arquivamento=entrada.arquivamento,
        )

        salvo = await self._repo_configuracao.salvar(configuracao)
        (
            horas_alocadas,
            sem_meta,
        ) = await self._repo_configuracao.calcular_horas_alocadas_projetos_ativos(entrada.espaco_id)
        meta_espaco = Decimal(str(espaco.meta_semanal or 30))

        balanco = calcular_balanco_carga_horaria(
            meta_espaco_horas=meta_espaco,
            horas_alocadas=horas_alocadas,
            projetos_sem_meta=sem_meta,
            politica=salvo.politica_carga_horaria,
        )

        return salvo, balanco
