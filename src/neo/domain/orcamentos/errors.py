"""Excecoes de dominio do bounded context Orcamentos."""

from __future__ import annotations


class ErroDeDominioOrcamento(Exception):
    """Base para erros de regra de negocio no contexto Orcamentos."""

    def __init__(self, codigo: str, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.campo = campo


class DadosLancamentoInvalidosError(ErroDeDominioOrcamento):
    """Dados do Lancamento ou do Teto violam restricoes de formato, limites ou consistencia."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__("dados_invalidos", mensagem, campo=campo)


class LancamentoNaoEncontradoError(ErroDeDominioOrcamento):
    """Lancamento inexistente ou nao pertencente ao Espaco informado."""

    def __init__(self, mensagem: str = "Lançamento não encontrado.") -> None:
        super().__init__("lancamento_nao_encontrado", mensagem)
