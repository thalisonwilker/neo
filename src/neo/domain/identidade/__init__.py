"""Bounded context Identidade."""

from neo.domain.identidade.entities import Espaco, FinalidadeDoToken, Usuario
from neo.domain.identidade.errors import (
    CredenciaisInvalidasError,
    DadosInvalidosError,
    EmailNaoConfirmadoError,
    ErroDeDominio,
    LinkInvalidoError,
    MuitasTentativasError,
    PrimeiroAcessoJaConcluidoError,
    PrimeiroAcessoPendenteError,
    TokenInvalidoError,
)
from neo.domain.identidade.ports import (
    EnviadorDeEmail,
    HasherDeSenha,
    RepositorioDeSessoes,
    RepositorioDeTentativas,
    RepositorioDeTokensDeConta,
    RepositorioDeUsuarios,
)
from neo.domain.identidade.value_objects import (
    Email,
    IdentidadeAutenticada,
    MetaSemanal,
    NomeDeExibicao,
    NomeDoEspaco,
    Senha,
    TipoEspaco,
)

__all__ = [
    "CredenciaisInvalidasError",
    "DadosInvalidosError",
    "Email",
    "EmailNaoConfirmadoError",
    "EnviadorDeEmail",
    "ErroDeDominio",
    "Espaco",
    "FinalidadeDoToken",
    "HasherDeSenha",
    "IdentidadeAutenticada",
    "LinkInvalidoError",
    "MetaSemanal",
    "MuitasTentativasError",
    "NomeDeExibicao",
    "NomeDoEspaco",
    "PrimeiroAcessoJaConcluidoError",
    "PrimeiroAcessoPendenteError",
    "RepositorioDeSessoes",
    "RepositorioDeTentativas",
    "RepositorioDeTokensDeConta",
    "RepositorioDeUsuarios",
    "Senha",
    "TipoEspaco",
    "TokenInvalidoError",
    "Usuario",
]
