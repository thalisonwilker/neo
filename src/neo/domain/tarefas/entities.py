"""Entidade agregada Tarefa do bounded context Tarefas."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from neo.domain.tarefas.errors import (
    DadosTarefaInvalidosError,
    TransferenciaMesmoProjetoError,
)
from neo.domain.tarefas.value_objects import (
    PrioridadeTarefa,
    StatusTarefa,
    hoje_oficial,
    validar_descricao_tarefa,
    validar_estimativa_horas,
    validar_periodo_tarefa,
    validar_titulo_tarefa,
)


def calcular_hash_payload_tarefa(
    *,
    projeto_id: UUID | None,
    titulo: str,
    descricao: str | None,
    status: StatusTarefa,
    prioridade: PrioridadeTarefa,
    data_inicio: date | None,
    prazo_final: date | None,
    estimativa_horas: Decimal | None,
) -> str:
    """Calcula SHA-256 canônico dos dados de criação da Tarefa para controle de idempotência."""
    corpo = {
        "projeto_id": str(projeto_id) if projeto_id is not None else None,
        "titulo": titulo,
        "descricao": descricao,
        "status": status.value,
        "prioridade": prioridade.value,
        "data_inicio": data_inicio.isoformat() if data_inicio is not None else None,
        "prazo_final": prazo_final.isoformat() if prazo_final is not None else None,
        "estimativa_horas": (
            format(estimativa_horas, "f") if estimativa_horas is not None else None
        ),
    }
    canonico = json.dumps(corpo, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


@dataclass
class Tarefa:
    """Entidade raiz do agregado Tarefa."""

    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    titulo: str
    descricao: str | None
    status: StatusTarefa
    prioridade: PrioridadeTarefa
    data_inicio: date | None
    prazo_final: date | None
    estimativa_horas: Decimal | None
    concluido_em: datetime | None
    chave_idempotencia: str | None
    hash_idempotencia: str | None
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None
    epico_id: UUID | None = None
    nome_epico: str | None = None

    @classmethod
    def criar(
        cls,
        *,
        espaco_id: UUID,
        projeto_id: UUID | None,
        criado_por_usuario_id: UUID,
        titulo: str,
        descricao: str | None = None,
        status: StatusTarefa = StatusTarefa.PENDENTE,
        prioridade: PrioridadeTarefa = PrioridadeTarefa.NORMAL,
        data_inicio: date | None = None,
        prazo_final: date | None = None,
        estimativa_horas: Decimal | float | str | None = None,
        epico_id: UUID | None = None,
        chave_idempotencia: str | None = None,
        hash_idempotencia: str | None = None,
        agora: datetime | None = None,
        id_tarefa: UUID | None = None,
    ) -> Tarefa:
        """Fabrica e valida uma nova instancia da entidade Tarefa."""
        if not isinstance(espaco_id, UUID):
            raise DadosTarefaInvalidosError("O ID do espaço é obrigatório.", campo="espaco_id")
        if projeto_id is not None and not isinstance(projeto_id, UUID):
            raise DadosTarefaInvalidosError("O ID do projeto é inválido.", campo="projeto_id")
        if not isinstance(criado_por_usuario_id, UUID):
            raise DadosTarefaInvalidosError(
                "O ID do usuário criador é obrigatório.",
                campo="criado_por_usuario_id",
            )

        titulo_validado = validar_titulo_tarefa(titulo)
        descricao_validada = validar_descricao_tarefa(descricao)
        estimativa_validada = validar_estimativa_horas(estimativa_horas)
        validar_periodo_tarefa(data_inicio, prazo_final)

        timestamp = agora or datetime.now(UTC)
        concluido_em = timestamp if status is StatusTarefa.CONCLUIDA else None
        hash_calculado = hash_idempotencia
        if hash_calculado is None and chave_idempotencia is not None:
            hash_calculado = calcular_hash_payload_tarefa(
                projeto_id=projeto_id,
                titulo=titulo_validado,
                descricao=descricao_validada,
                status=status,
                prioridade=prioridade,
                data_inicio=data_inicio,
                prazo_final=prazo_final,
                estimativa_horas=estimativa_validada,
            )

        return cls(
            id=id_tarefa or uuid4(),
            espaco_id=espaco_id,
            projeto_id=projeto_id,
            criado_por_usuario_id=criado_por_usuario_id,
            titulo=titulo_validado,
            descricao=descricao_validada,
            status=status,
            prioridade=prioridade,
            data_inicio=data_inicio,
            prazo_final=prazo_final,
            estimativa_horas=estimativa_validada,
            concluido_em=concluido_em,
            chave_idempotencia=chave_idempotencia,
            hash_idempotencia=hash_calculado,
            criado_em=timestamp,
            atualizado_em=timestamp,
            epico_id=epico_id,
        )

    def alterar_status(self, novo_status: StatusTarefa, agora: datetime | None = None) -> None:
        """Altera o status da tarefa garantindo a consistencia de concluido_em."""
        if novo_status is self.status:
            return

        timestamp = agora or datetime.now(UTC)
        if novo_status is StatusTarefa.CONCLUIDA:
            self.concluido_em = timestamp
        elif self.status is StatusTarefa.CONCLUIDA:
            self.concluido_em = None

        self.status = novo_status
        self.atualizado_em = timestamp

    def atualizar(
        self,
        *,
        titulo: str,
        descricao: str | None,
        status: StatusTarefa,
        prioridade: PrioridadeTarefa,
        data_inicio: date | None,
        prazo_final: date | None,
        estimativa_horas: Decimal | float | str | None,
        epico_id: UUID | None = None,
        agora: datetime | None = None,
    ) -> None:
        """Atualiza dados cadastrais da tarefa preservando concluido_em quando status nao mudar."""
        titulo_validado = validar_titulo_tarefa(titulo)
        descricao_validada = validar_descricao_tarefa(descricao)
        estimativa_validada = validar_estimativa_horas(estimativa_horas)
        validar_periodo_tarefa(data_inicio, prazo_final)

        timestamp = agora or datetime.now(UTC)

        if status is not self.status:
            if status is StatusTarefa.CONCLUIDA:
                self.concluido_em = timestamp
            elif self.status is StatusTarefa.CONCLUIDA:
                self.concluido_em = None
            self.status = status

        self.titulo = titulo_validado
        self.descricao = descricao_validada
        self.prioridade = prioridade
        self.data_inicio = data_inicio
        self.prazo_final = prazo_final
        self.estimativa_horas = estimativa_validada
        self.epico_id = epico_id
        self.atualizado_em = timestamp

    def transferir_projeto(self, novo_projeto_id: UUID, agora: datetime | None = None) -> None:
        """Transfere a tarefa para outro projeto do mesmo espaco."""
        if not isinstance(novo_projeto_id, UUID):
            raise DadosTarefaInvalidosError(
                "O ID do novo projeto é obrigatório.",
                campo="novo_projeto_id",
            )
        if novo_projeto_id == self.projeto_id:
            raise TransferenciaMesmoProjetoError()

        timestamp = agora or datetime.now(UTC)
        self.projeto_id = novo_projeto_id
        self.atualizado_em = timestamp

    def esta_atrasada(self, data_referencia: date | None = None) -> bool:
        """Verifica se a tarefa esta atrasada em relacao a data civil de referencia."""
        if self.prazo_final is None:
            return False
        if self.status in (StatusTarefa.CONCLUIDA, StatusTarefa.CANCELADA):
            return False
        referencia = data_referencia or hoje_oficial()
        return self.prazo_final < referencia
