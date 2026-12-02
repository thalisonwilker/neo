"""Caso de uso ListarEpicos."""

from __future__ import annotations

from uuid import UUID

from neo.application.epicos.dtos import EpicoDTO
from neo.domain.epicos.ports import RepositorioDeEpicos
from neo.domain.epicos.value_objects import StatusEpico


class ListarEpicos:
    """Lista Épicos do Espaço ou de um Projeto com contagem de tarefas e progresso."""

    def __init__(self, repositorio: RepositorioDeEpicos) -> None:
        self._repositorio = repositorio

    async def executar(
        self,
        espaco_id: UUID,
        *,
        projeto_id: UUID | None = None,
        status: StatusEpico | None = None,
    ) -> list[EpicoDTO]:
        epicos = await self._repositorio.listar_por_espaco(
            espaco_id, projeto_id=projeto_id, status=status
        )
        return [EpicoDTO.de_dominio(e) for e in epicos]
