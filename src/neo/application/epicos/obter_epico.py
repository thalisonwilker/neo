"""Caso de uso ObterEpico."""

from __future__ import annotations

from uuid import UUID

from neo.application.epicos.dtos import EpicoDTO
from neo.domain.epicos.errors import EpicoNaoEncontradoError
from neo.domain.epicos.ports import RepositorioDeEpicos
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class ObterEpico:
    """Obtém detalhes de um Épico garantindo que pertence ao Espaço."""

    def __init__(
        self,
        repositorio: RepositorioDeEpicos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
    ) -> None:
        self._repositorio = repositorio
        self._leitor_projetos = leitor_projetos

    async def executar(self, espaco_id: UUID, epico_id: UUID) -> EpicoDTO:
        epico = await self._repositorio.obter_por_id(epico_id)
        if epico is None:
            raise EpicoNaoEncontradoError("Épico não encontrado.")

        projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
            espaco_id, epico.projeto_id
        )
        if projeto is None:
            raise EpicoNaoEncontradoError("Épico não encontrado neste Espaço.")

        epico.nome_projeto = projeto.nome
        return EpicoDTO.de_dominio(epico)
