"""Portas do bounded context Orcamentos."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from neo.domain.orcamentos.entities import Lancamento
from neo.domain.orcamentos.value_objects import CriteriosListagemLancamentos, Mes


@dataclass(frozen=True)
class ProjetoResumoOrcamento:
    """Dados minimos de um Projeto para o contexto de Orcamentos (ACL)."""

    id: UUID
    nome: str
    status: str


@dataclass(frozen=True)
class AgregadoLancamentos:
    """Soma de lancamentos por projeto, mes e tipo."""

    projeto_id: UUID | None
    mes: Mes
    tipo: str
    total_centavos: int


@dataclass(frozen=True)
class TotaisListagem:
    """Totais (em centavos) dos lancamentos que atendem aos filtros da listagem."""

    receitas_centavos: int
    despesas_centavos: int


class LeitorDeProjetosParaOrcamentos(Protocol):
    """Porta ACL para ler Projetos sem acoplar os agregados."""

    async def obter_projeto(
        self, espaco_id: UUID, projeto_id: UUID
    ) -> ProjetoResumoOrcamento | None:
        """Obtem o Projeto se pertencer ao Espaco."""
        ...

    async def listar_projetos(self, espaco_id: UUID) -> list[ProjetoResumoOrcamento]:
        """Lista todos os Projetos do Espaco, por nome."""
        ...


class RepositorioDeOrcamentos(Protocol):
    """Porta de persistencia de Lancamentos e Tetos por Projeto."""

    async def salvar(self, lancamento: Lancamento) -> None:
        """Insere ou atualiza um Lancamento."""
        ...

    async def obter_por_id(self, espaco_id: UUID, lancamento_id: UUID) -> Lancamento | None:
        """Obtem um Lancamento garantindo o Espaco."""
        ...

    async def listar(
        self, espaco_id: UUID, criterios: CriteriosListagemLancamentos
    ) -> tuple[list[Lancamento], int, TotaisListagem]:
        """Lista paginado por data decrescente, com total de itens e totais por tipo."""
        ...

    async def excluir(self, espaco_id: UUID, lancamento_id: UUID) -> None:
        """Remove um Lancamento do Espaco."""
        ...

    async def agregar(
        self, espaco_id: UUID, *, desde: Mes | None = None, ate: Mes | None = None
    ) -> list[AgregadoLancamentos]:
        """Soma lancamentos por (projeto, mes, tipo) no intervalo de meses (inclusivo)."""
        ...

    async def obter_tetos(self, espaco_id: UUID) -> dict[UUID, int]:
        """Mapa projeto_id -> teto planejado em centavos para o Espaco."""
        ...

    async def definir_teto(self, projeto_id: UUID, valor_centavos: int | None) -> None:
        """Define ou remove (None) o teto planejado do Projeto."""
        ...
