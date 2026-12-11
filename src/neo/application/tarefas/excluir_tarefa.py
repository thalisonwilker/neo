"""Caso de uso: Excluir Tarefa com confirmacao."""

from __future__ import annotations

import logging
from uuid import UUID

from neo.application.identidade.obter_usuario import ObterUsuario
from neo.domain.identidade import IdentidadeAutenticada, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
)
from neo.domain.tarefas.errors import TarefaNaoEncontradaError
from neo.domain.tarefas.ports import RepositorioDeTarefas

logger = logging.getLogger("neo.application.tarefas")


class ExcluirTarefa:
    """Exclui permanentemente uma tarefa do espaco."""

    def __init__(
        self,
        tarefas: RepositorioDeTarefas,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_usuario: ObterUsuario,
    ) -> None:
        self._tarefas = tarefas
        self._leitor_espaco = leitor_espaco
        self._obter_usuario = obter_usuario

    async def executar(
        self,
        identidade: IdentidadeAutenticada,
        espaco_id: UUID,
        tarefa_id: UUID,
    ) -> None:
        """Executa a exclusao da tarefa."""
        usuario = await self._obter_usuario.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()

        tarefa = await self._tarefas.obter_por_id(espaco_id, tarefa_id)
        if tarefa is None:
            raise TarefaNaoEncontradaError()

        await self._tarefas.excluir(espaco_id, tarefa_id)

        logger.info(
            "evento=TarefaExcluida usuario_id=%s espaco_id=%s tarefa_id=%s projeto_id=%s",
            usuario.id,
            espaco_id,
            tarefa_id,
            tarefa.projeto_id,
        )
