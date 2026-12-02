"""Exceções de domínio do agregado Épico."""

from __future__ import annotations


class EpicoError(Exception):
    """Exceção base do domínio de Épicos."""


class DadosEpicoInvalidosError(EpicoError):
    """Dados de criação ou atualização do Épico violam regras de domínio."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.campo = campo


class EpicoNaoEncontradoError(EpicoError):
    """Épico solicitado não foi localizado ou não pertence ao contexto."""
