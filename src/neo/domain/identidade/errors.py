"""Excecoes de dominio do bounded context Identidade."""

from __future__ import annotations


class ErroDeDominio(Exception):
    """Base para erros de regra de negocio no contexto Identidade."""

    def __init__(self, codigo: str, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.campo = campo


class DadosInvalidosError(ErroDeDominio):
    """Dados informados violam restricoes de formato ou tamanho."""

    def __init__(self, mensagem: str, *, campo: str | None = None) -> None:
        super().__init__("dados_invalidos", mensagem, campo=campo)


class TokenInvalidoError(ErroDeDominio):
    """Token de sessao ausente, expirado, adulterado ou fora das regras de confianca."""

    def __init__(self, mensagem: str = "Token de autenticação inválido ou ausente.") -> None:
        super().__init__("token_invalido", mensagem)


class PrimeiroAcessoJaConcluidoError(ErroDeDominio):
    """Tentativa de repetir o Primeiro acesso de um Usuario que ja o concluiu."""

    def __init__(self, mensagem: str = "O primeiro acesso já foi concluído.") -> None:
        super().__init__("primeiro_acesso_ja_concluido", mensagem)


class PrimeiroAcessoPendenteError(ErroDeDominio):
    """Acao que exige o Primeiro acesso concluido (ex.: criar Espaco) pedida antes dele."""

    def __init__(
        self, mensagem: str = "Conclua o primeiro acesso antes de criar um espaço."
    ) -> None:
        super().__init__("primeiro_acesso_pendente", mensagem)


class CredenciaisInvalidasError(ErroDeDominio):
    """E-mail ou senha incorretos, sem revelar qual."""

    def __init__(self, mensagem: str = "E-mail ou senha incorretos.") -> None:
        super().__init__("credenciais_invalidas", mensagem)


class EmailNaoConfirmadoError(ErroDeDominio):
    """Senha correta, mas o e-mail ainda nao foi confirmado."""

    def __init__(
        self, mensagem: str = "Confirme seu e-mail. Enviamos um novo link para você."
    ) -> None:
        super().__init__("email_nao_confirmado", mensagem)


class MuitasTentativasError(ErroDeDominio):
    """Limite de tentativas de entrada excedido."""

    def __init__(
        self, mensagem: str = "Muitas tentativas. Aguarde alguns minutos e tente de novo."
    ) -> None:
        super().__init__("muitas_tentativas", mensagem)


class LinkInvalidoError(ErroDeDominio):
    """Token de conta inexistente, expirado ou ja usado."""

    def __init__(self, mensagem: str = "Este link é inválido ou já expirou.") -> None:
        super().__init__("link_invalido", mensagem)
