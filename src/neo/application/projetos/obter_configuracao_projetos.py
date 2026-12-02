"""Caso de uso: obter configuracao e balanço de carga horaria do modulo Projetos (0046)."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    TIPOS_ESPACO_COM_PROJETOS,
    BalancoCargaHorariaEspaco,
    ConfiguracaoDeProjetosDoEspaco,
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    PoliticaCargaHoraria,
    RepositorioDeConfiguracaoProjetosEspaco,
    TipoEspacoNaoSuportadoError,
)


def calcular_balanco_carga_horaria(
    meta_espaco_horas: Decimal,
    horas_alocadas: Decimal,
    projetos_sem_meta: int,
    politica: PoliticaCargaHoraria,
) -> BalancoCargaHorariaEspaco:
    """Calcula indicadores de alocacao semanal e sobrecarga."""
    horas_disponiveis = meta_espaco_horas - horas_alocadas
    if meta_espaco_horas > Decimal("0.0"):
        percentual = (horas_alocadas / meta_espaco_horas) * Decimal("100.0")
    else:
        percentual = Decimal("0.0")
    em_sobrecarga = horas_alocadas > meta_espaco_horas

    return BalancoCargaHorariaEspaco(
        meta_semanal_espaco=meta_espaco_horas,
        horas_alocadas_projetos=horas_alocadas,
        horas_disponiveis=horas_disponiveis,
        percentual_comprometimento=round(percentual, 1),
        em_sobrecarga=em_sobrecarga,
        projetos_continuos_sem_meta=projetos_sem_meta,
        politica=politica,
    )


class ObterConfiguracaoProjetosEspaco:
    """Recupera configuracao e balanço de carga horaria de um Espaco Trabalho."""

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
        espaco_id: UUID,
    ) -> tuple[ConfiguracaoDeProjetosDoEspaco, BalancoCargaHorariaEspaco]:
        """Valida autorizacao e retorna configuracao existente/padrao com balanco de carga."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if espaco.tipo not in TIPOS_ESPACO_COM_PROJETOS:
            raise TipoEspacoNaoSuportadoError()

        configuracao = await self._repo_configuracao.obter_ou_criar_padrao(espaco_id)
        (
            horas_alocadas,
            sem_meta,
        ) = await self._repo_configuracao.calcular_horas_alocadas_projetos_ativos(espaco_id)
        meta_espaco = Decimal(str(espaco.meta_semanal or 30))

        balanco = calcular_balanco_carga_horaria(
            meta_espaco_horas=meta_espaco,
            horas_alocadas=horas_alocadas,
            projetos_sem_meta=sem_meta,
            politica=configuracao.politica_carga_horaria,
        )

        return configuracao, balanco
