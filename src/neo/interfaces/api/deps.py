"""Dependencias FastAPI para autenticacao e resolucao de contexto."""

from __future__ import annotations

from typing import cast

from fastapi import Request

from neo.application.identidade import Contas
from neo.domain.identidade import IdentidadeAutenticada, TokenInvalidoError

COOKIE_DE_SESSAO = "neo_sessao"


def obter_contas(request: Request) -> Contas:
    """Casos de uso de contas montados no estado da aplicacao."""
    return cast(Contas, request.app.state.contas)


async def obter_identidade_autenticada(request: Request) -> IdentidadeAutenticada:
    """Resolve o Usuario a partir do cookie de Sessao (0052 AC-6)."""
    token = request.cookies.get(COOKIE_DE_SESSAO)
    if not token:
        raise TokenInvalidoError()
    usuario_id = await obter_contas(request).usuario_da_sessao(token)
    if usuario_id is None:
        raise TokenInvalidoError()
    return IdentidadeAutenticada(usuario_id)
