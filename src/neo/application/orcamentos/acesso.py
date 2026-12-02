"""Resolucao comum de acesso: usuario autenticado, Espaco proprio e do tipo Trabalho."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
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
    obter_ou_criar: ObterOuCriarUsuario,
    leitor_espaco: LeitorDeEspacoParaProjetos,
    identidade: IdentidadeExterna,
    espaco_id: UUID,
) -> ContextoDeAcesso:
    """Valida primeiro acesso, propriedade do Espaco (404 neutro) e tipo Trabalho (422)."""
    usuario = await obter_ou_criar.executar(identidade)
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
