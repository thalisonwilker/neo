"""Caso de uso AlterarStatusEpico."""

from __future__ import annotations

from uuid import UUID

from neo.application.epicos.dtos import EpicoDTO
from neo.domain.epicos.errors import EpicoNaoEncontradoError
from neo.domain.epicos.ports import RepositorioDeEpicos
from neo.domain.epicos.value_objects import StatusEpico
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class AlterarStatusEpico:
    """Altera o status de um Épico no Espaço."""

    def __init__(
        self,
        repositorio: RepositorioDeEpicos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
    ) -> None:
        self._repositorio = repositorio
        self._leitor_projetos = leitor_projetos

    async def executar(
        self,
        espaco_id: UUID,
        epico_id: UUID,
        novo_status: StatusEpico,
    ) -> EpicoDTO:
        epico = await self._repositorio.obter_por_id(epico_id)
        if epico is None:
            raise EpicoNaoEncontradoError("Épico não encontrado.")

        projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
            espaco_id, epico.projeto_id
        )
        if projeto is None:
            raise EpicoNaoEncontradoError("Épico não encontrado neste Espaço.")

        epico.alterar_status(novo_status)
        epico.nome_projeto = projeto.nome
        await self._repositorio.salvar(epico)
        return EpicoDTO.de_dominio(epico)
