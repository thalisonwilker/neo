"""Objetos de valor do bounded context Orcamentos (valores em centavos de BRL)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from uuid import UUID

from neo.domain.orcamentos.errors import DadosLancamentoInvalidosError

VALOR_MAXIMO_CENTAVOS = 99_999_999_999
DESCRICAO_MAXIMA = 200
DATA_MINIMA = date(2000, 1, 1)
DATA_MAXIMA = date(2100, 12, 31)
MESES_DA_EVOLUCAO = 6


class TipoLancamento(StrEnum):
    """Natureza do Lancamento."""

    RECEITA = "receita"
    DESPESA = "despesa"

    @classmethod
    def parse(cls, valor: str) -> TipoLancamento:
        """Converte texto em TipoLancamento ou levanta erro de dados invalidos."""
        try:
            return cls(str(valor).strip().lower())
        except ValueError:
            raise DadosLancamentoInvalidosError(
                "O tipo deve ser 'receita' ou 'despesa'.", campo="tipo"
            ) from None


def validar_valor_centavos(valor: int, *, campo: str = "valor_centavos") -> int:
    """Valida valor inteiro positivo em centavos."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise DadosLancamentoInvalidosError(
            "O valor deve ser um número inteiro em centavos.", campo=campo
        )
    if valor <= 0:
        raise DadosLancamentoInvalidosError("O valor deve ser maior que zero.", campo=campo)
    if valor > VALOR_MAXIMO_CENTAVOS:
        raise DadosLancamentoInvalidosError("O valor excede o limite permitido.", campo=campo)
    return valor


def validar_descricao(descricao: str) -> str:
    """Valida descricao obrigatoria de 1 a 200 caracteres apos remover espacos nas pontas."""
    texto = (descricao or "").strip()
    if not texto:
        raise DadosLancamentoInvalidosError("A descrição é obrigatória.", campo="descricao")
    if len(texto) > DESCRICAO_MAXIMA:
        raise DadosLancamentoInvalidosError(
            f"A descrição deve ter no máximo {DESCRICAO_MAXIMA} caracteres.", campo="descricao"
        )
    return texto


def validar_data(valor: date) -> date:
    """Valida data do lancamento dentro de uma faixa plausivel."""
    if not isinstance(valor, date) or not DATA_MINIMA <= valor <= DATA_MAXIMA:
        raise DadosLancamentoInvalidosError("A data informada é inválida.", campo="data")
    return valor


@dataclass(frozen=True, order=True)
class Mes:
    """Mes civil (ano e mes)."""

    ano: int
    mes: int

    @classmethod
    def parse(cls, bruto: str, *, campo: str = "mes") -> Mes:
        """Converte `AAAA-MM` em Mes."""
        try:
            ano_txt, mes_txt = bruto.strip().split("-")
            ano, mes = int(ano_txt), int(mes_txt)
            if len(ano_txt) != 4 or not 1 <= mes <= 12:
                raise ValueError
            date(ano, mes, 1)
        except ValueError:
            raise DadosLancamentoInvalidosError(
                "O mês deve estar no formato AAAA-MM.", campo=campo
            ) from None
        return cls(ano, mes)

    @classmethod
    def de_data(cls, valor: date) -> Mes:
        """Mes que contem a data."""
        return cls(valor.year, valor.month)

    def primeiro_dia(self) -> date:
        """Primeiro dia do mes."""
        return date(self.ano, self.mes, 1)

    def proximo(self) -> Mes:
        """Mes seguinte."""
        return Mes(self.ano + 1, 1) if self.mes == 12 else Mes(self.ano, self.mes + 1)

    def anterior(self) -> Mes:
        """Mes anterior."""
        return Mes(self.ano - 1, 12) if self.mes == 1 else Mes(self.ano, self.mes - 1)

    def __str__(self) -> str:
        return f"{self.ano:04d}-{self.mes:02d}"


def ultimos_meses(ate: Mes, quantidade: int = MESES_DA_EVOLUCAO) -> list[Mes]:
    """Lista `quantidade` meses terminando em `ate`, do mais antigo ao mais recente."""
    meses = [ate]
    while len(meses) < quantidade:
        meses.insert(0, meses[0].anterior())
    return meses


@dataclass(frozen=True)
class CriteriosListagemLancamentos:
    """Filtros e paginacao da listagem de lancamentos."""

    tipo: TipoLancamento | None = None
    projeto_id: UUID | None = None
    mes: Mes | None = None
    busca: str | None = None
    pagina: int = 1
    tamanho_pagina: int = 20

    def __post_init__(self) -> None:
        if self.pagina < 1:
            raise DadosLancamentoInvalidosError(
                "A página deve ser maior ou igual a 1.", campo="pagina"
            )
        if not 1 <= self.tamanho_pagina <= 100:
            raise DadosLancamentoInvalidosError(
                "O tamanho da página deve ser entre 1 e 100 itens.", campo="tamanho_pagina"
            )
