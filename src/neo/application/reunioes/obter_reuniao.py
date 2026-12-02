"""Caso de uso ObterReuniao."""

from __future__ import annotations

from uuid import UUID

from neo.application.reunioes.dtos import ReuniaoDTO
from neo.domain.reunioes.errors import ReuniaoNaoEncontradaError
from neo.domain.reunioes.ports import RepositorioDeReunioes
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class ObterReuniao:
    """Obtém detalhes de uma Reunião validando pertencimento ao Espaço."""

    def __init__(
        self,
        repositorio: RepositorioDeReunioes,
        leitor_projetos: LeitorDeProjetosParaTarefas,
    ) -> None:
        self._repositorio = repositorio
        self._leitor_projetos = leitor_projetos

    async def executar(self, espaco_id: UUID, reuniao_id: UUID) -> ReuniaoDTO:
        reuniao = await self._repositorio.obter_por_id(reuniao_id)
        if reuniao is None or reuniao.espaco_id != espaco_id:
            raise ReuniaoNaoEncontradaError("Reunião não encontrada neste Espaço.")

        if reuniao.projeto_id is not None:
            proj = await self._leitor_projetos.obter_projeto_para_tarefas(
                espaco_id, reuniao.projeto_id
            )
            if proj is not None:
                reuniao.nome_projeto = proj.nome

        return ReuniaoDTO.de_dominio(reuniao)
