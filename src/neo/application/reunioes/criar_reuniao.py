"""Caso de uso CriarReuniao."""

from __future__ import annotations

from uuid import UUID

from neo.application.reunioes.dtos import CriarReuniaoDTO, ReuniaoDTO
from neo.domain.reunioes import Reuniao
from neo.domain.reunioes.errors import ReuniaoNaoEncontradaError
from neo.domain.reunioes.ports import RepositorioDeReunioes
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class CriarReuniao:
    """Orquestra a criação e persistência de uma Reunião no Espaço."""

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
        criado_por_usuario_id: UUID,
        dto: CriarReuniaoDTO,
    ) -> ReuniaoDTO:
        nome_projeto: str | None = None
        if dto.projeto_id is not None:
            projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
                espaco_id, dto.projeto_id
            )
            if projeto is None:
                raise ReuniaoNaoEncontradaError(
                    "Projeto não encontrado ou não pertence a este Espaço."
                )
            nome_projeto = projeto.nome

        reuniao = Reuniao.criar(
            espaco_id=espaco_id,
            criado_por_usuario_id=criado_por_usuario_id,
            titulo=dto.titulo,
            data_inicio=dto.data_inicio,
            data_fim=dto.data_fim,
            projeto_id=dto.projeto_id,
            link_url=dto.link_url,
            pauta=dto.pauta,
            status=dto.status,
        )
        reuniao.nome_projeto = nome_projeto
        await self._repositorio.salvar(reuniao)
        return ReuniaoDTO.de_dominio(reuniao)
