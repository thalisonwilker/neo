"""Caso de uso ExcluirReuniao."""

from __future__ import annotations

from uuid import UUID

from neo.domain.reunioes.errors import ReuniaoNaoEncontradaError
from neo.domain.reunioes.ports import RepositorioDeReunioes


class ExcluirReuniao:
    """Remove uma Reunião pertencente ao Espaço."""

    def __init__(self, repositorio: RepositorioDeReunioes) -> None:
        self._repositorio = repositorio

    async def executar(self, espaco_id: UUID, reuniao_id: UUID) -> None:
        reuniao = await self._repositorio.obter_por_id(reuniao_id)
        if reuniao is None or reuniao.espaco_id != espaco_id:
            raise ReuniaoNaoEncontradaError("Reunião não encontrada neste Espaço.")

        await self._repositorio.excluir(reuniao_id)
