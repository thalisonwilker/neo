"""Entidade Lancamento do bounded context Orcamentos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from neo.domain.orcamentos.errors import DadosLancamentoInvalidosError
from neo.domain.orcamentos.value_objects import (
    TipoLancamento,
    validar_data,
    validar_descricao,
    validar_valor_centavos,
)


@dataclass
class Lancamento:
    """Receita ou despesa de um Espaco Trabalho, opcionalmente ligada a um Projeto."""

    id: UUID
    espaco_id: UUID
    projeto_id: UUID | None
    criado_por_usuario_id: UUID
    tipo: TipoLancamento
    valor_centavos: int
    data: date
    descricao: str
    criado_em: datetime
    atualizado_em: datetime
    nome_projeto: str | None = None

    @classmethod
    def criar(
        cls,
        *,
        espaco_id: UUID,
        criado_por_usuario_id: UUID,
        tipo: TipoLancamento,
        valor_centavos: int,
        data: date,
        descricao: str,
        projeto_id: UUID | None = None,
        agora: datetime | None = None,
    ) -> Lancamento:
        """Fabrica e valida um novo Lancamento."""
        if not isinstance(espaco_id, UUID):
            raise DadosLancamentoInvalidosError("O ID do espaço é obrigatório.", campo="espaco_id")
        timestamp = agora or datetime.now(UTC)
        return cls(
            id=uuid4(),
            espaco_id=espaco_id,
            projeto_id=projeto_id,
            criado_por_usuario_id=criado_por_usuario_id,
            tipo=tipo,
            valor_centavos=validar_valor_centavos(valor_centavos),
            data=validar_data(data),
            descricao=validar_descricao(descricao),
            criado_em=timestamp,
            atualizado_em=timestamp,
        )

    def atualizar(
        self,
        *,
        tipo: TipoLancamento,
        valor_centavos: int,
        data: date,
        descricao: str,
        projeto_id: UUID | None,
        agora: datetime | None = None,
    ) -> None:
        """Substitui os dados editaveis validando cada um."""
        self.tipo = tipo
        self.valor_centavos = validar_valor_centavos(valor_centavos)
        self.data = validar_data(data)
        self.descricao = validar_descricao(descricao)
        self.projeto_id = projeto_id
        self.atualizado_em = agora or datetime.now(UTC)

    @property
    def valor_com_sinal_centavos(self) -> int:
        """Valor positivo para receita e negativo para despesa."""
        return self.valor_centavos if self.tipo is TipoLancamento.RECEITA else -self.valor_centavos
