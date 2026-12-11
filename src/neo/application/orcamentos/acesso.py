"""Resolucao comum de acesso: usuario autenticado, Espaco proprio e do tipo Trabalho."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from neo.application.identidade.obter_usuario import ObterUsuario
from neo.domain.identidade import IdentidadeAutenticada, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    TipoEspacoNaoSuportadoError,
)


@dataclass(frozen=True)
class ContextoDeAcesso:
    """Usuario e Espaco ja autorizados para operar Orcamentos."""

    usuario_id: UUID
    espaco_id: UUID


async def resolver_acesso(
    obter_usuario: ObterUsuario,
    leitor_espaco: LeitorDeEspacoParaProjetos,
    identidade: IdentidadeAutenticada,
    espaco_id: UUID,
) -> ContextoDeAcesso:
    """Valida primeiro acesso, propriedade do Espaco (404 neutro) e tipo Trabalho (422)."""
    usuario = await obter_usuario.executar(identidade)
    if not usuario.primeiro_acesso_concluido:
        raise PrimeiroAcessoPendenteError()
    espaco = await leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
    if espaco is None:
        raise EspacoNaoEncontradoError()
    if espaco.tipo != "trabalho":
        raise TipoEspacoNaoSuportadoError(
            "Orçamentos só estão disponíveis em Espaços do tipo Trabalho."
        )
    return ContextoDeAcesso(usuario_id=usuario.id, espaco_id=espaco_id)
