"""Caso de uso: Editar dados cadastrais de uma Tarefa."""

from __future__ import annotations

import logging

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import EntradaEditarTarefa, RespostaTarefa
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
)
from neo.domain.tarefas.errors import TarefaNaoEncontradaError
from neo.domain.tarefas.ports import RepositorioDeTarefas
from neo.domain.tarefas.value_objects import (
    PrioridadeTarefa,
    StatusTarefa,
    hoje_oficial,
)

logger = logging.getLogger("neo.application.tarefas")


class EditarTarefa:
    """Atualiza dados cadastrais de uma tarefa existente."""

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
        entrada: EntradaEditarTarefa,
    ) -> RespostaTarefa:
        """Executa a edicao da tarefa."""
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

        status = StatusTarefa.parse(entrada.status)
        prioridade = PrioridadeTarefa.parse(entrada.prioridade)

        tarefa.atualizar(
            titulo=entrada.titulo,
            descricao=entrada.descricao,
            status=status,
            prioridade=prioridade,
            data_inicio=entrada.data_inicio,
            prazo_final=entrada.prazo_final,
            estimativa_horas=entrada.estimativa_horas,
            epico_id=entrada.epico_id,
        )

        await self._tarefas.salvar(tarefa)

        logger.info(
            "evento=TarefaAtualizada usuario_id=%s espaco_id=%s tarefa_id=%s status=%s",
            usuario.id,
            entrada.espaco_id,
            tarefa.id,
            tarefa.status.value,
        )

        return RespostaTarefa.de_entidade(tarefa, hoje_oficial())
