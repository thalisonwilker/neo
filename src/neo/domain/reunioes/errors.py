"""Exceções de domínio do agregado Reunião."""

from __future__ import annotations


class ReuniaoError(Exception):
    """Exceção base do domínio de Reuniões."""


class DadosReuniaoInvalidosError(ReuniaoError):
    """Dados de criação ou atualização da Reunião violam regras de domínio."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.campo = campo


class ReuniaoNaoEncontradaError(ReuniaoError):
    """Reunião solicitada não foi localizada ou não pertence ao contexto."""
