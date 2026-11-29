"""Portas do bounded context Projetos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from neo.domain.projetos.entities import Projeto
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
