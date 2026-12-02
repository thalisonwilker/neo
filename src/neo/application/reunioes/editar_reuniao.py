"""Caso de uso EditarReuniao."""

from __future__ import annotations

from uuid import UUID

from neo.application.reunioes.dtos import EditarReuniaoDTO, ReuniaoDTO
from neo.domain.reunioes.errors import ReuniaoNaoEncontradaError
from neo.domain.reunioes.ports import RepositorioDeReunioes
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class EditarReuniao:
    """Atualiza dados cadastrais de uma Reunião existente."""

    def __init__(
        self,
        repositorio: RepositorioDeReunioes,
        leitor_projetos: LeitorDeProjetosParaTarefas,
    ) -> None:
        self._repositorio = repositorio
        self._leitor_projetos = leitor_projetos

    async def executar(
        self,
        espaco_id: UUID,
        reuniao_id: UUID,
        dto: EditarReuniaoDTO,
    ) -> ReuniaoDTO:
        reuniao = await self._repositorio.obter_por_id(reuniao_id)
        if reuniao is None or reuniao.espaco_id != espaco_id:
            raise ReuniaoNaoEncontradaError("Reunião não encontrada neste Espaço.")

        novo_projeto_id = dto.projeto_id if dto.projeto_id is not None else reuniao.projeto_id
        nome_projeto: str | None = None
        if novo_projeto_id is not None:
            proj = await self._leitor_projetos.obter_projeto_para_tarefas(
                espaco_id, novo_projeto_id
            )
            if proj is None:
                raise ReuniaoNaoEncontradaError(
                    "Projeto não encontrado ou não pertence a este Espaço."
                )
            nome_projeto = proj.nome

        reuniao.atualizar(
            titulo=dto.titulo,
            projeto_id=dto.projeto_id,
            data_inicio=dto.data_inicio,
            data_fim=dto.data_fim,
            link_url=dto.link_url,
            pauta=dto.pauta,
            status=dto.status,
        )
        reuniao.nome_projeto = nome_projeto
        await self._repositorio.salvar(reuniao)
        return ReuniaoDTO.de_dominio(reuniao)
