"""Caso de uso: obter um Projeto (e configuracao) validando Espaco e isolamento (0044)."""

from __future__ import annotations

from uuid import UUID

from neo.application.identidade.obter_usuario import ObterUsuario
from neo.domain.identidade import IdentidadeAutenticada
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    Projeto,
    ProjetoNaoEncontradoError,
    RepositorioDeProjetos,
)


class ObterProjeto:
    """Recupera um Projeto pertencente ao Espaco autorizado do Usuario."""

    def __init__(
        self,
        projetos: RepositorioDeProjetos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_usuario: ObterUsuario,
    ) -> None:
        self._projetos = projetos
        self._leitor_espaco = leitor_espaco
        self._obter_usuario = obter_usuario

    async def executar(
        self,
        identidade: IdentidadeAutenticada,
        *,
        espaco_id: UUID,
        projeto_id: UUID | None,
    ) -> Projeto:
        """Retorna o Projeto ou levanta erro especifico para Espaco vs Projeto nao encontrado."""
        usuario = await self._obter_usuario.executar(identidade)
        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if projeto_id is None:
            raise ProjetoNaoEncontradoError()

        projeto = await self._projetos.buscar_por_id_no_espaco(espaco.id, projeto_id)
        if projeto is None:
            raise ProjetoNaoEncontradoError()
        return projeto
