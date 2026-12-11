"""Caso de uso: carregar o Usuario de uma identidade autenticada."""

from __future__ import annotations

from neo.domain.identidade import (
    IdentidadeAutenticada,
    RepositorioDeUsuarios,
    TokenInvalidoError,
    Usuario,
)


class ObterUsuario:
    """Resolve o Usuario dono da Sessao."""

    def __init__(self, usuarios: RepositorioDeUsuarios) -> None:
        self._usuarios = usuarios

    async def executar(self, identidade: IdentidadeAutenticada) -> Usuario:
        """Retorna o Usuario; uma Sessao sem conta correspondente e recusada."""
        usuario = await self._usuarios.buscar_por_id(identidade.usuario_id)
        if usuario is None:
            raise TokenInvalidoError()
        return usuario
