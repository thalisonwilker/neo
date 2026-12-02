"""Caso de uso: Alterar status de uma Tarefa (transicao inline)."""

from __future__ import annotations

import logging

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import EntradaAlterarStatusTarefa, RespostaTarefa
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
)
from neo.domain.tarefas.errors import TarefaNaoEncontradaError
from neo.domain.tarefas.ports import RepositorioDeTarefas
from neo.domain.tarefas.value_objects import StatusTarefa, hoje_oficial

logger = logging.getLogger("neo.application.tarefas")


class AlterarStatusTarefa:
    """Modifica o status de uma tarefa e ajusta concluido_em."""

    def __init__(
        self,
        tarefas: RepositorioDeTarefas,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._tarefas = tarefas
        self._leitor_espaco = leitor_espaco
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        entrada: EntradaAlterarStatusTarefa,
    ) -> RespostaTarefa:
        """Executa a alteracao de status da tarefa."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(
            entrada.espaco_id,
            usuario.id,
        )
        if espaco is None:
            raise EspacoNaoEncontradoError()

        tarefa = await self._tarefas.obter_por_id(entrada.espaco_id, entrada.tarefa_id)
        if tarefa is None:
            raise TarefaNaoEncontradaError()

        novo_status = StatusTarefa.parse(entrada.status)
        status_anterior = tarefa.status

        tarefa.alterar_status(novo_status)
        await self._tarefas.salvar(tarefa)

        logger.info(
            "evento=StatusTarefaAlterado usuario_id=%s espaco_id=%s tarefa_id=%s de=%s para=%s",
            usuario.id,
            entrada.espaco_id,
            tarefa.id,
            status_anterior.value,
            novo_status.value,
        )

        return RespostaTarefa.de_entidade(tarefa, hoje_oficial())
