"""Caso de uso ListarReunioes."""

from __future__ import annotations

from uuid import UUID

from neo.application.reunioes.dtos import ReuniaoDTO
from neo.domain.reunioes.ports import RepositorioDeReunioes
from neo.domain.reunioes.value_objects import StatusReuniao


class ListarReunioes:
    """Lista reuniões pertencentes a um Espaço ordenadas por data de início."""

    def __init__(self, repositorio: RepositorioDeReunioes) -> None:
        self._repositorio = repositorio

    async def executar(
        self,
        espaco_id: UUID,
        *,
        status: StatusReuniao | None = None,
        projeto_id: UUID | None = None,
    ) -> list[ReuniaoDTO]:
        reunioes = await self._repositorio.listar_por_espaco(
            espaco_id, status=status, projeto_id=projeto_id
        )
        return [ReuniaoDTO.de_dominio(r) for r in reunioes]
