"""Caso de uso: Transferir Tarefa entre projetos elegiveis do mesmo Espaco."""

from __future__ import annotations

import logging

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import EntradaTransferirTarefa, RespostaTarefa
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    ProjetoNaoEncontradoError,
    TipoEspacoNaoSuportadoError,
    espaco_suporta_projetos,
)
from neo.domain.tarefas.errors import (
    ProjetoSemRecursoTarefasError,
    ProjetoStatusInvalidoParaTarefasError,
    TarefaNaoEncontradaError,
    TransferenciaMesmoProjetoError,
)
from neo.domain.tarefas.ports import (
    LeitorDeProjetosParaTarefas,
    RepositorioDeTarefas,
)
from neo.domain.tarefas.value_objects import hoje_oficial

logger = logging.getLogger("neo.application.tarefas")


class TransferirTarefa:
    """Transfere uma tarefa para outro projeto elegivel do mesmo espaco."""

    def __init__(
        self,
        tarefas: RepositorioDeTarefas,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._tarefas = tarefas
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        entrada: EntradaTransferirTarefa,
    ) -> RespostaTarefa:
        """Executa a transferencia de projeto da tarefa."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(
            entrada.espaco_id,
            usuario.id,
        )
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if not espaco_suporta_projetos(espaco.tipo):
            raise TipoEspacoNaoSuportadoError(
                "Tarefas só podem ser transferidas entre projetos em Espaços com Projetos."
            )

        tarefa = await self._tarefas.obter_por_id(entrada.espaco_id, entrada.tarefa_id)
        if tarefa is None:
            raise TarefaNaoEncontradaError()

        if entrada.novo_projeto_id == tarefa.projeto_id:
            raise TransferenciaMesmoProjetoError()

        novo_projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
            entrada.espaco_id,
            entrada.novo_projeto_id,
        )
        if novo_projeto is None:
            raise ProjetoNaoEncontradoError()

        if not novo_projeto.recurso_tarefas_habilitado:
            raise ProjetoSemRecursoTarefasError(campo="novo_projeto_id")

        if not novo_projeto.elegivel_para_novas_tarefas:
            raise ProjetoStatusInvalidoParaTarefasError(campo="novo_projeto_id")

        projeto_origem_id = tarefa.projeto_id
        tarefa.transferir_projeto(novo_projeto.id)
        tarefa.nome_projeto = novo_projeto.nome

        await self._tarefas.salvar(tarefa)

        logger.info(
            "evento=TarefaTransferida usuario_id=%s espaco_id=%s tarefa_id=%s de_projeto=%s para_projeto=%s",
            usuario.id,
            entrada.espaco_id,
            tarefa.id,
            projeto_origem_id,
            novo_projeto.id,
        )

        return RespostaTarefa.de_entidade(tarefa, hoje_oficial())
