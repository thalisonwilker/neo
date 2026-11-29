"""Portas do bounded context Projetos."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from neo.domain.projetos.entities import ConfiguracaoDeProjetosDoEspaco, Projeto
from neo.domain.projetos.value_objects import (
    ChaveIdempotencia,
    CriteriosListagemProjetos,
    ResultadoListagemProjetos,
)


@dataclass(frozen=True)
class ResumoEspacoProprietario:
    """Visao minima de um Espaco fornecida por Identidade via ACL."""

    id: UUID
    usuario_id: UUID
    tipo: str
    meta_semanal: int = 30


class LeitorDeEspacoParaProjetos(Protocol):
    """Porta ACL para verificar propriedade e tipo do Espaco sem acoplar agregados."""

    async def obter_espaco_do_usuario(
        self,
        espaco_id: UUID,
        usuario_id: UUID,
    ) -> ResumoEspacoProprietario | None: ...


class RepositorioDeProjetos(Protocol):
    """Porta de persistencia transacional de Projeto e ConfiguracaoDeProjeto."""

    async def criar_com_configuracao(self, projeto: Projeto) -> tuple[Projeto, bool]: ...

    async def buscar_por_id_no_espaco(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> Projeto | None: ...

    async def buscar_por_chave_idempotencia(
        self,
        espaco_id: UUID,
        chave: ChaveIdempotencia,
    ) -> Projeto | None: ...

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        criterios: CriteriosListagemProjetos,
    ) -> ResultadoListagemProjetos: ...


class RepositorioDeConfiguracaoProjetosEspaco(Protocol):
    """Porta de persistencia para ConfiguracaoDeProjetosDoEspaco e calculo de carga horaria."""

    async def obter_ou_criar_padrao(
        self,
        espaco_id: UUID,
    ) -> ConfiguracaoDeProjetosDoEspaco: ...

    async def salvar(
        self,
        configuracao: ConfiguracaoDeProjetosDoEspaco,
    ) -> ConfiguracaoDeProjetosDoEspaco: ...

    async def calcular_horas_alocadas_projetos_ativos(
        self,
        espaco_id: UUID,
    ) -> tuple[Decimal, int]:
        """Retorna (soma_horas_semanais_projetos_continuos_ativos, qtd_projetos_continuos_sem_meta)."""
        ...
