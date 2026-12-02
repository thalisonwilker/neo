"""Contratos de portas para o bounded context Tarefas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

from neo.domain.tarefas.entities import Tarefa
from neo.domain.tarefas.value_objects import (
    CriteriosListagemTarefas,
    IndicadoresTarefas,
)


@dataclass(frozen=True)
class ProjetoResumoTarefas:
    """Dados essenciais do projeto para validacao de elegibilidade de tarefas."""

    id: UUID
    espaco_id: UUID
    nome: str
    status: str
    recurso_tarefas_habilitado: bool

    @property
    def elegivel_para_novas_tarefas(self) -> bool:
        """Verifica se o projeto pode receber novas tarefas ou transferencias."""
        if not self.recurso_tarefas_habilitado:
            return False
        return self.status.lower() in ("planejamento", "em_andamento", "pausado")


class LeitorDeProjetosParaTarefas(Protocol):
    """Porta para leitura e validacao de projetos pelo contexto de Tarefas."""

    async def obter_projeto_para_tarefas(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> ProjetoResumoTarefas | None:
        """Obtem informacoes do projeto garantindo que pertence ao espaco."""
        ...

    async def listar_projetos_elegiveis(
        self,
        espaco_id: UUID,
    ) -> list[ProjetoResumoTarefas]:
        """Lista todos os projetos elegiveis do espaco para novas tarefas."""
        ...


class RepositorioDeTarefas(Protocol):
    """Porta de persistencia para o agregado Tarefa."""

    async def salvar(self, tarefa: Tarefa) -> None:
        """Persiste ou atualiza uma tarefa no banco."""
        ...

    async def obter_por_id(self, espaco_id: UUID, tarefa_id: UUID) -> Tarefa | None:
        """Obtem uma tarefa pelo ID garantindo pertencimento ao espaco informado."""
        ...

    async def obter_por_idempotencia(
        self,
        espaco_id: UUID,
        chave_idempotencia: str,
    ) -> Tarefa | None:
        """Busca tarefa criada com chave de idempotencia em um espaco."""
        ...

    async def listar(
        self,
        espaco_id: UUID,
        criterios: CriteriosListagemTarefas,
    ) -> tuple[list[Tarefa], int]:
        """Lista tarefas paginadas com filtros deterministas."""
        ...

    async def obter_indicadores(
        self,
        espaco_id: UUID,
        projeto_id: UUID | None = None,
        data_referencia: date | None = None,
    ) -> IndicadoresTarefas:
        """Calcula agregacoes e indicadores do espaco ou projeto."""
        ...

    async def excluir(self, espaco_id: UUID, tarefa_id: UUID) -> None:
        """Remove permanentemente uma tarefa."""
        ...
