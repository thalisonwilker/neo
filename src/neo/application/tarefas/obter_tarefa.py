"""Caso de uso: Obter detalhes de uma Tarefa."""

from __future__ import annotations

from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import RespostaTarefa
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
)
from neo.domain.tarefas.errors import TarefaNaoEncontradaError
from neo.domain.tarefas.ports import RepositorioDeTarefas
from neo.domain.tarefas.value_objects import hoje_oficial


class ObterTarefa:
    """Busca uma tarefa especifica garantindo autorizacao no espaco."""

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
        espaco_id: UUID,
        tarefa_id: UUID,
    ) -> RespostaTarefa:
        """Executa a busca da tarefa."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()

        tarefa = await self._tarefas.obter_por_id(espaco_id, tarefa_id)
        if tarefa is None:
            raise TarefaNaoEncontradaError()

        return RespostaTarefa.de_entidade(tarefa, hoje_oficial())
