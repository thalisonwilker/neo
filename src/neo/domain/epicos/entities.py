"""Entidade agregada Épico."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from neo.domain.epicos.errors import DadosEpicoInvalidosError
from neo.domain.epicos.value_objects import (
    StatusEpico,
    validar_descricao_epico,
    validar_periodo_epico,
    validar_titulo_epico,
)


@dataclass
class Epico:
    """Entidade raiz do agregado Épico."""

    id: UUID
    projeto_id: UUID
    titulo: str
    descricao: str | None
    status: StatusEpico
    data_inicio: date | None
    data_alvo: date | None
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None
    total_tarefas: int = 0
    tarefas_concluidas: int = 0

    @property
    def percentual_conclusao(self) -> float:
        """Calcula percentual de conclusão do épico com 1 casa decimal."""
        if self.total_tarefas <= 0:
            return 0.0
        return round((self.tarefas_concluidas / self.total_tarefas) * 100, 1)

    @classmethod
    def criar(
        cls,
        *,
        projeto_id: UUID,
        titulo: str,
        descricao: str | None = None,
        status: StatusEpico = StatusEpico.PLANEJAMENTO,
        data_inicio: date | None = None,
        data_alvo: date | None = None,
        agora: datetime | None = None,
        id_epico: UUID | None = None,
    ) -> Epico:
        """Fabrica e valida um novo Épico."""
        if not isinstance(projeto_id, UUID):
            raise DadosEpicoInvalidosError("O ID do projeto é obrigatório.", campo="projeto_id")

        titulo_valido = validar_titulo_epico(titulo)
        descricao_valida = validar_descricao_epico(descricao)
        validar_periodo_epico(data_inicio, data_alvo)

        ts = agora or datetime.now(UTC)

        return cls(
            id=id_epico or uuid4(),
            projeto_id=projeto_id,
            titulo=titulo_valido,
            descricao=descricao_valida,
            status=status,
            data_inicio=data_inicio,
            data_alvo=data_alvo,
            criado_em=ts,
            atualizado_em=ts,
        )

    def atualizar(
        self,
        *,
        titulo: str | None = None,
        descricao: str | None = None,
        status: StatusEpico | None = None,
        data_inicio: date | None = None,
        data_alvo: date | None = None,
        agora: datetime | None = None,
    ) -> None:
        """Atualiza campos do Épico respeitando invariantes."""
        novo_titulo = validar_titulo_epico(titulo) if titulo is not None else self.titulo
        nova_descricao = (
            validar_descricao_epico(descricao) if descricao is not None else self.descricao
        )
        novo_status = status if status is not None else self.status
        nova_inicio = data_inicio if data_inicio is not None else self.data_inicio
        nova_alvo = data_alvo if data_alvo is not None else self.data_alvo

        validar_periodo_epico(nova_inicio, nova_alvo)

        self.titulo = novo_titulo
        self.descricao = nova_descricao
        self.status = novo_status
        self.data_inicio = nova_inicio
        self.data_alvo = nova_alvo
        self.atualizado_em = agora or datetime.now(UTC)

    def alterar_status(self, novo_status: StatusEpico, *, agora: datetime | None = None) -> None:
        """Altera o status do Épico."""
        self.status = novo_status
        self.atualizado_em = agora or datetime.now(UTC)
