"""Portas de repositório e interfaces do agregado Épico."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from neo.domain.epicos.entities import Epico
from neo.domain.epicos.value_objects import StatusEpico


class RepositorioDeEpicos(Protocol):
    """Porta para persistência e consulta do agregado Épico."""

    async def salvar(self, epico: Epico) -> None:
        """Persiste ou atualiza um Épico."""
        ...

    async def obter_por_id(self, epico_id: UUID) -> Epico | None:
        """Obtém um Épico pelo seu identificador único."""
        ...

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        *,
        projeto_id: UUID | None = None,
        status: StatusEpico | None = None,
    ) -> list[Epico]:
        """Lista Épicos pertencentes aos projetos de um Espaço com progresso calculado."""
        ...

    async def listar_por_projeto(self, projeto_id: UUID) -> list[Epico]:
        """Lista Épicos diretamente vinculados a um Projeto."""
        ...

    async def excluir(self, epico_id: UUID) -> None:
        """Remove um Épico (desvinculando tarefas associadas)."""
        ...
