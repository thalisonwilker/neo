"""Excecoes de dominio do bounded context Tarefas."""

from __future__ import annotations


class ErroDeDominioTarefa(Exception):
    """Base para erros de regra de negocio no contexto Tarefas."""

    def __init__(self, codigo: str, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.campo = campo


class DadosTarefaInvalidosError(ErroDeDominioTarefa):
    """Dados informados para Tarefa violam restricoes de formato, limites ou consistencia."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__("dados_invalidos", mensagem, campo=campo)


class TarefaNaoEncontradaError(ErroDeDominioTarefa):
    """Tarefa inexistente ou nao pertencente ao Espaco/Projeto informado."""

    def __init__(self, mensagem: str = "Tarefa não encontrada.") -> None:
        super().__init__("tarefa_nao_encontrada", mensagem)


class ProjetoSemRecursoTarefasError(ErroDeDominioTarefa):
    """Tentativa de criar ou transferir tarefa para projeto com recurso desabilitado."""

    def __init__(
        self,
        mensagem: str = "O projeto selecionado não possui o recurso de tarefas habilitado.",
        *,
        campo: str | None = "projeto_id",
    ) -> None:
        super().__init__("projeto_sem_recurso_tarefas", mensagem, campo=campo)


class ProjetoStatusInvalidoParaTarefasError(ErroDeDominioTarefa):
    """Tentativa de criar ou transferir tarefa para projeto em status inelegivel."""

    def __init__(
        self,
        mensagem: str = (
            "Novas tarefas só podem ser criadas em projetos com status planejamento, "
            "em andamento ou pausado."
        ),
        *,
        campo: str | None = "projeto_id",
    ) -> None:
        super().__init__("projeto_status_invalido_para_tarefas", mensagem, campo=campo)


class TransferenciaMesmoProjetoError(ErroDeDominioTarefa):
    """Tentativa de transferir uma tarefa para o proprio projeto ao qual ela ja pertence."""

    def __init__(
        self,
        mensagem: str = "A tarefa já pertence a este projeto.",
        *,
        campo: str | None = "novo_projeto_id",
    ) -> None:
        super().__init__("transferencia_mesmo_projeto", mensagem, campo=campo)


class ChaveIdempotenciaTarefaConflitanteError(ErroDeDominioTarefa):
    """Chave de idempotencia reutilizada com payload divergente."""

    def __init__(
        self,
        mensagem: str = "Esta chave de idempotência já foi usada com dados diferentes.",
    ) -> None:
        super().__init__("idempotencia_conflitante", mensagem)
