"""Hash de senha com Argon2id."""

from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError


class HasherArgon2:
    """Adapter de `HasherDeSenha` com os parametros recomendados da biblioteca."""

    def __init__(self) -> None:
        self._hasher = PasswordHasher()

    def gerar(self, senha: str) -> str:
        return self._hasher.hash(senha)

    def conferir(self, senha_hash: str, senha: str) -> bool:
        try:
            return self._hasher.verify(senha_hash, senha)
        except (Argon2Error, InvalidHashError):
            return False
