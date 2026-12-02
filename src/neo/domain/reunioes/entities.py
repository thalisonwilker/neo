"""Entidade agregada Reunião."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from neo.domain.reunioes.errors import DadosReuniaoInvalidosError
from neo.domain.reunioes.value_objects import (
    StatusReuniao,
    validar_link_url_reuniao,
    validar_pauta_reuniao,
    validar_periodo_reuniao,
    validar_titulo_reuniao,
)


@dataclass
class Reuniao:
    """Entidade raiz do agregado Reunião."""

    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    titulo: str
    data_inicio: datetime
    data_fim: datetime
    link_url: str | None
    pauta: str | None
    status: StatusReuniao
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None

    @classmethod
    def criar(
        cls,
        *,
        espaco_id: UUID,
        criado_por_usuario_id: UUID,
        titulo: str,
        data_inicio: datetime,
        data_fim: datetime | None = None,
        projeto_id: UUID | None = None,
        link_url: str | None = None,
        pauta: str | None = None,
        status: StatusReuniao = StatusReuniao.AGENDADA,
        agora: datetime | None = None,
        id_reuniao: UUID | None = None,
    ) -> Reuniao:
        """Fabrica e valida uma nova Reunião."""
        if not isinstance(espaco_id, UUID):
            raise DadosReuniaoInvalidosError("O ID do espaço é obrigatório.", campo="espaco_id")
        if not isinstance(criado_por_usuario_id, UUID):
            raise DadosReuniaoInvalidosError(
                "O ID do usuário criador é obrigatório.", campo="criado_por_usuario_id"
            )

        titulo_valido = validar_titulo_reuniao(titulo)
        link_valido = validar_link_url_reuniao(link_url)
        pauta_valida = validar_pauta_reuniao(pauta)

        fim_efetivo = data_fim or data_inicio
        validar_periodo_reuniao(data_inicio, fim_efetivo)

        ts = agora or datetime.now(UTC)

        return cls(
            id=id_reuniao or uuid4(),
            espaco_id=espaco_id,
            projeto_id=projeto_id,
            criado_por_usuario_id=criado_por_usuario_id,
            titulo=titulo_valido,
            data_inicio=data_inicio,
            data_fim=fim_efetivo,
            link_url=link_valido,
            pauta=pauta_valida,
            status=status,
            criado_em=ts,
            atualizado_em=ts,
        )

    def atualizar(
        self,
        *,
        titulo: str | None = None,
        projeto_id: UUID | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        link_url: str | None = None,
        pauta: str | None = None,
        status: StatusReuniao | None = None,
        agora: datetime | None = None,
    ) -> None:
        """Atualiza campos da Reunião respeitando regras de domínio."""
        novo_titulo = validar_titulo_reuniao(titulo) if titulo is not None else self.titulo
        novo_link = validar_link_url_reuniao(link_url) if link_url is not None else self.link_url
        nova_pauta = validar_pauta_reuniao(pauta) if pauta is not None else self.pauta
        novo_status = status if status is not None else self.status
        nova_inicio = data_inicio if data_inicio is not None else self.data_inicio
        nova_fim = data_fim if data_fim is not None else self.data_fim

        validar_periodo_reuniao(nova_inicio, nova_fim)

        self.titulo = novo_titulo
        self.projeto_id = projeto_id if projeto_id is not None else self.projeto_id
        self.data_inicio = nova_inicio
        self.data_fim = nova_fim
        self.link_url = novo_link
        self.pauta = nova_pauta
        self.status = novo_status
        self.atualizado_em = agora or datetime.now(UTC)

    def marcar_realizada(self, *, agora: datetime | None = None) -> None:
        """Transiciona o status para realizada."""
        self.status = StatusReuniao.REALIZADA
        self.atualizado_em = agora or datetime.now(UTC)

    def cancelar(self, *, agora: datetime | None = None) -> None:
        """Transiciona o status para cancelada."""
        self.status = StatusReuniao.CANCELADA
        self.atualizado_em = agora or datetime.now(UTC)

    def reabrir(self, *, agora: datetime | None = None) -> None:
        """Retorna o status para agendada."""
        self.status = StatusReuniao.AGENDADA
        self.atualizado_em = agora or datetime.now(UTC)
