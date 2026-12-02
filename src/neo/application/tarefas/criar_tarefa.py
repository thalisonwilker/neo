"""Caso de uso: Criar Tarefa (em Projeto elegivel ou avulsa, conforme o tipo do Espaco)."""

from __future__ import annotations

import logging

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import EntradaCriarTarefa
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    ProjetoNaoEncontradoError,
    espaco_suporta_projetos,
)
from neo.domain.tarefas.entities import Tarefa, calcular_hash_payload_tarefa
from neo.domain.tarefas.errors import (
    ChaveIdempotenciaTarefaConflitanteError,
    DadosTarefaInvalidosError,
    ProjetoSemRecursoTarefasError,
    ProjetoStatusInvalidoParaTarefasError,
)
from neo.domain.tarefas.ports import (
    LeitorDeProjetosParaTarefas,
    RepositorioDeTarefas,
)
from neo.domain.tarefas.value_objects import (
    ChaveIdempotenciaTarefa,
    PrioridadeTarefa,
    StatusTarefa,
    validar_descricao_tarefa,
    validar_estimativa_horas,
    validar_periodo_tarefa,
    validar_titulo_tarefa,
)

logger = logging.getLogger("neo.application.tarefas")


class CriarTarefa:
    """Cria uma nova Tarefa de forma idempotente em um projeto elegivel."""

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
        entrada: EntradaCriarTarefa,
    ) -> tuple[Tarefa, bool]:
        """Executa a validacao e persistencia da tarefa."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(
            entrada.espaco_id,
            usuario.id,
        )
        if espaco is None:
            raise EspacoNaoEncontradoError()
        projeto = None
        if espaco_suporta_projetos(espaco.tipo):
            if entrada.projeto_id is None:
                raise DadosTarefaInvalidosError(
                    "Selecione o projeto da tarefa.",
                    campo="projeto_id",
                )
            projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
                entrada.espaco_id,
                entrada.projeto_id,
            )
            if projeto is None:
                raise ProjetoNaoEncontradoError()
            if not projeto.recurso_tarefas_habilitado:
                raise ProjetoSemRecursoTarefasError()
            if not projeto.elegivel_para_novas_tarefas:
                raise ProjetoStatusInvalidoParaTarefasError()
        elif entrada.projeto_id is not None:
            raise DadosTarefaInvalidosError(
                "Tarefas deste tipo de Espaço são avulsas e não aceitam projeto.",
                campo="projeto_id",
            )
        projeto_id = projeto.id if projeto is not None else None

        titulo = validar_titulo_tarefa(entrada.titulo)
        descricao = validar_descricao_tarefa(entrada.descricao)
        status = StatusTarefa.parse(entrada.status)
        prioridade = PrioridadeTarefa.parse(entrada.prioridade)
        validar_periodo_tarefa(entrada.data_inicio, entrada.prazo_final)
        estimativa = validar_estimativa_horas(entrada.estimativa_horas)

        chave = ChaveIdempotenciaTarefa.de_string_opcional(entrada.chave_idempotencia)
        hash_payload = None
        if chave is not None:
            hash_payload = calcular_hash_payload_tarefa(
                projeto_id=projeto_id,
                titulo=titulo,
                descricao=descricao,
                status=status,
                prioridade=prioridade,
                data_inicio=entrada.data_inicio,
                prazo_final=entrada.prazo_final,
                estimativa_horas=estimativa,
            )
            existente = await self._tarefas.obter_por_idempotencia(entrada.espaco_id, chave.valor)
            if existente is not None:
                if existente.hash_idempotencia == hash_payload:
                    existente.nome_projeto = projeto.nome if projeto else None
                    return existente, False
                raise ChaveIdempotenciaTarefaConflitanteError()

        tarefa = Tarefa.criar(
            espaco_id=entrada.espaco_id,
            projeto_id=projeto_id,
            criado_por_usuario_id=usuario.id,
            titulo=titulo,
            descricao=descricao,
            status=status,
            prioridade=prioridade,
            data_inicio=entrada.data_inicio,
            prazo_final=entrada.prazo_final,
            estimativa_horas=estimativa,
            epico_id=entrada.epico_id,
            chave_idempotencia=chave.valor if chave else None,
            hash_idempotencia=hash_payload,
        )
        tarefa.nome_projeto = projeto.nome if projeto else None

        await self._tarefas.salvar(tarefa)

        logger.info(
            "evento=TarefaCriada usuario_id=%s espaco_id=%s projeto_id=%s tarefa_id=%s status=%s",
            usuario.id,
            entrada.espaco_id,
            projeto_id,
            tarefa.id,
            tarefa.status.value,
        )

        return tarefa, True
