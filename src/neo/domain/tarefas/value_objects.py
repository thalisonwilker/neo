"""Value objects e enumeracoes do bounded context Tarefas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from uuid import UUID
from zoneinfo import ZoneInfo

from neo.domain.tarefas.errors import DadosTarefaInvalidosError

FUSO_HORARIO_OFICIAL = ZoneInfo("America/Sao_Paulo")

_MAX_TITULO = 150
_MAX_DESCRICAO = 5000
_MAX_ESTIMATIVA = Decimal("9999.99")
_MIN_ESTIMATIVA = Decimal("0.00")
_MAX_CHAVE_IDEMPOTENCIA = 128
_DUAS_CASAS = Decimal("0.01")


def hoje_oficial() -> date:
    """Retorna a data civil corrente no fuso America/Sao_Paulo."""
    return datetime.now(FUSO_HORARIO_OFICIAL).date()


class StatusTarefa(StrEnum):
    """Status do ciclo de vida da Tarefa."""

    PENDENTE = "pendente"
    EM_ANDAMENTO = "em_andamento"
    BLOQUEADA = "bloqueada"
    CONCLUIDA = "concluida"
    CANCELADA = "cancelada"

    @classmethod
    def parse(cls, valor: str) -> StatusTarefa:
        """Valida e converte texto em StatusTarefa."""
        if not isinstance(valor, str):
            raise DadosTarefaInvalidosError("Status de tarefa inválido.", campo="status")
        normalizado = valor.strip().lower()
        try:
            return cls(normalizado)
        except ValueError as exc:
            opcoes = ", ".join(s.value for s in cls)
            raise DadosTarefaInvalidosError(
                f"Status de tarefa inválido. Escolha entre: {opcoes}.",
                campo="status",
            ) from exc


class PrioridadeTarefa(StrEnum):
    """Nivel de prioridade da Tarefa."""

    BAIXA = "baixa"
    NORMAL = "normal"
    ALTA = "alta"
    URGENTE = "urgente"

    @classmethod
    def parse(cls, valor: str) -> PrioridadeTarefa:
        """Valida e converte texto em PrioridadeTarefa."""
        if not isinstance(valor, str):
            raise DadosTarefaInvalidosError("Prioridade de tarefa inválida.", campo="prioridade")
        normalizado = valor.strip().lower()
        try:
            return cls(normalizado)
        except ValueError as exc:
            opcoes = ", ".join(p.value for p in cls)
            raise DadosTarefaInvalidosError(
                f"Prioridade de tarefa inválida. Escolha entre: {opcoes}.",
                campo="prioridade",
            ) from exc


class CampoOrdenacaoTarefa(StrEnum):
    """Campos disponiveis para ordenacao de tarefas."""

    CRIADO_EM = "criado_em"
    PRAZO_FINAL = "prazo_final"
    PRIORIDADE = "prioridade"
    TITULO = "titulo"

    @classmethod
    def parse(cls, valor: str | None) -> CampoOrdenacaoTarefa:
        """Converte texto em CampoOrdenacaoTarefa ou retorna CRIADO_EM por padrao."""
        if valor is None or not valor.strip():
            return cls.CRIADO_EM
        normalizado = valor.strip().lower()
        try:
            return cls(normalizado)
        except ValueError as exc:
            opcoes = ", ".join(c.value for c in cls)
            raise DadosTarefaInvalidosError(
                f"Campo de ordenação inválido. Escolha entre: {opcoes}.",
                campo="ordenar_por",
            ) from exc


class DirecaoOrdenacao(StrEnum):
    """Direcao de ordenacao: ascendente ou descendente."""

    ASC = "asc"
    DESC = "desc"

    @classmethod
    def parse(cls, valor: str | None) -> DirecaoOrdenacao:
        """Converte texto em DirecaoOrdenacao ou retorna DESC por padrao."""
        if valor is None or not valor.strip():
            return cls.DESC
        normalizado = valor.strip().lower()
        try:
            return cls(normalizado)
        except ValueError as exc:
            raise DadosTarefaInvalidosError(
                "Direção de ordenação inválida. Use 'asc' ou 'desc'.",
                campo="ordem",
            ) from exc


@dataclass(frozen=True)
class ChaveIdempotenciaTarefa:
    """Chave opaca enviada no header Idempotency-Key (1 a 128 caracteres)."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str) or not self.valor.strip():
            raise DadosTarefaInvalidosError(
                "A chave de idempotência não pode ser vazia.",
                campo="Idempotency-Key",
            )
        limpo = self.valor.strip()
        if len(limpo) > _MAX_CHAVE_IDEMPOTENCIA:
            raise DadosTarefaInvalidosError(
                f"A chave de idempotência deve ter no máximo {_MAX_CHAVE_IDEMPOTENCIA} caracteres.",
                campo="Idempotency-Key",
            )
        object.__setattr__(self, "valor", limpo)

    @classmethod
    def de_string_opcional(cls, valor: str | None) -> ChaveIdempotenciaTarefa | None:
        """Instancia a chave apenas se valor foi fornecido."""
        if valor is None or not valor.strip():
            return None
        return cls(valor)


@dataclass(frozen=True)
class CriteriosListagemTarefas:
    """Parametros estruturados para busca e paginacao de tarefas."""

    busca: str | None = None
    projeto_id: UUID | None = None
    epico_id: UUID | None = None
    apenas_com_prazo: bool = False
    status: StatusTarefa | None = None
    prioridade: PrioridadeTarefa | None = None
    ordenar_por: CampoOrdenacaoTarefa = CampoOrdenacaoTarefa.CRIADO_EM
    ordem: DirecaoOrdenacao = DirecaoOrdenacao.DESC
    pagina: int = 1
    tamanho_pagina: int = 20

    def __post_init__(self) -> None:
        if self.pagina < 1:
            raise DadosTarefaInvalidosError("A página deve ser maior ou igual a 1.", campo="pagina")
        if self.tamanho_pagina < 1 or self.tamanho_pagina > 100:
            raise DadosTarefaInvalidosError(
                "O tamanho da página deve ser entre 1 e 100 itens.",
                campo="tamanho_pagina",
            )


@dataclass(frozen=True)
class IndicadoresTarefas:
    """Indicadores consolidados de tarefas com percentual de conclusao."""

    total: int
    pendentes: int
    em_andamento: int
    bloqueadas: int
    concluidas: int
    canceladas: int
    atrasadas: int
    percentual_conclusao: float

    @classmethod
    def calcular(
        cls,
        *,
        total: int,
        pendentes: int,
        em_andamento: int,
        bloqueadas: int,
        concluidas: int,
        canceladas: int,
        atrasadas: int,
    ) -> IndicadoresTarefas:
        """Calcula o percentual de conclusao excluindo canceladas e tratando divisao por zero."""
        denominador = total - canceladas
        if denominador > 0:
            percentual = round((concluidas / denominador) * 100.0, 1)
        else:
            percentual = 0.0
        return cls(
            total=total,
            pendentes=pendentes,
            em_andamento=em_andamento,
            bloqueadas=bloqueadas,
            concluidas=concluidas,
            canceladas=canceladas,
            atrasadas=atrasadas,
            percentual_conclusao=percentual,
        )


def validar_titulo_tarefa(titulo: str) -> str:
    """Normaliza e valida o titulo da tarefa (1 a 150 caracteres)."""
    if not isinstance(titulo, str) or not titulo.strip():
        raise DadosTarefaInvalidosError("O título da tarefa é obrigatório.", campo="titulo")
    limpo = titulo.strip()
    if len(limpo) > _MAX_TITULO:
        raise DadosTarefaInvalidosError(
            f"O título da tarefa deve ter no máximo {_MAX_TITULO} caracteres.",
            campo="titulo",
        )
    return limpo


def validar_descricao_tarefa(descricao: str | None) -> str | None:
    """Valida tamanho maximo da descricao (ate 5000 caracteres)."""
    if descricao is None:
        return None
    limpo = descricao.strip()
    if not limpo:
        return None
    if len(limpo) > _MAX_DESCRICAO:
        raise DadosTarefaInvalidosError(
            f"A descrição deve ter no máximo {_MAX_DESCRICAO} caracteres.",
            campo="descricao",
        )
    return limpo


def validar_estimativa_horas(valor: Decimal | float | str | None) -> Decimal | None:
    """Valida estimativa de horas (nao negativa, ate 9999.99)."""
    if valor is None:
        return None
    try:
        dec = Decimal(str(valor)).quantize(_DUAS_CASAS)
    except (InvalidOperation, ValueError) as exc:
        raise DadosTarefaInvalidosError(
            "A estimativa de horas deve ser um número decimal válido.",
            campo="estimativa_horas",
        ) from exc
    if dec < _MIN_ESTIMATIVA or dec > _MAX_ESTIMATIVA:
        raise DadosTarefaInvalidosError(
            f"A estimativa de horas deve estar entre {_MIN_ESTIMATIVA} e {_MAX_ESTIMATIVA}.",
            campo="estimativa_horas",
        )
    return dec


def validar_periodo_tarefa(data_inicio: date | None, prazo_final: date | None) -> None:
    """Garante que prazo_final >= data_inicio quando ambas forem informadas."""
    if data_inicio is not None and prazo_final is not None and prazo_final < data_inicio:
        raise DadosTarefaInvalidosError(
            "O prazo final não pode ser anterior à data de início.",
            campo="prazo_final",
        )
