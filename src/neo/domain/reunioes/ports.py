"""Portas de repositório e interfaces do agregado Reunião."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from neo.domain.reunioes.entities import Reuniao
from neo.domain.reunioes.value_objects import StatusReuniao


class RepositorioDeReunioes(Protocol):
    """Porta para persistência e consulta do agregado Reunião."""

    async def salvar(self, reuniao: Reuniao) -> None:
        """Persiste ou atualiza uma Reunião."""
        ...

    async def obter_por_id(self, reuniao_id: UUID) -> Reuniao | None:
        """Obtém uma Reunião pelo identificador único."""
        ...

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        *,
        status: StatusReuniao | None = None,
        projeto_id: UUID | None = None,
    ) -> list[Reuniao]:
        """Lista reuniões pertencentes a um Espaço ordenadas por data_inicio."""
        ...

    async def excluir(self, reuniao_id: UUID) -> None:
        """Remove uma Reunião."""
        ...
