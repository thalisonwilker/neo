"""Caso de uso CriarEpico."""

from __future__ import annotations

from uuid import UUID

from neo.application.epicos.dtos import CriarEpicoDTO, EpicoDTO
from neo.domain.epicos import Epico
from neo.domain.epicos.errors import DadosEpicoInvalidosError, EpicoNaoEncontradoError
from neo.domain.epicos.ports import RepositorioDeEpicos
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas


class CriarEpico:
    """Orquestra a criação e persistência de um novo Épico vinculado a um projeto elegível."""

    def __init__(
        self,
        repositorio: RepositorioDeEpicos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
    ) -> None:
        self._repositorio = repositorio
        self._leitor_projetos = leitor_projetos

    async def executar(self, espaco_id: UUID, dto: CriarEpicoDTO) -> EpicoDTO:
        projeto = await self._leitor_projetos.obter_projeto_para_tarefas(espaco_id, dto.projeto_id)
        if projeto is None:
            raise EpicoNaoEncontradoError("Projeto não encontrado ou não pertence a este Espaço.")

        if not projeto.elegivel_para_novas_tarefas:
            raise DadosEpicoInvalidosError(
                f"O projeto '{projeto.nome}' não está elegível para receber épicos (status={projeto.status}).",
                campo="projeto_id",
            )

        epico = Epico.criar(
            projeto_id=dto.projeto_id,
            titulo=dto.titulo,
            descricao=dto.descricao,
            status=dto.status,
            data_inicio=dto.data_inicio,
            data_alvo=dto.data_alvo,
        )
        epico.nome_projeto = projeto.nome
        await self._repositorio.salvar(epico)
        return EpicoDTO.de_dominio(epico)
