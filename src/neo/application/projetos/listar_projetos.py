"""Caso de uso: listar Projetos com filtros, ordenacao, paginacao e contadores (0045)."""

from __future__ import annotations

from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    TIPOS_ESPACO_COM_PROJETOS,
    CriteriosListagemProjetos,
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    RepositorioDeProjetos,
    ResultadoListagemProjetos,
    TipoEspacoNaoSuportadoError,
)


class ListarProjetos:
    """Consulta paginada de Projetos dentro de um Espaco Trabalho autorizado."""

    def __init__(
        self,
        projetos: RepositorioDeProjetos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._projetos = projetos
        self._leitor_espaco = leitor_espaco
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        *,
        espaco_id: UUID,
        criterios: CriteriosListagemProjetos,
    ) -> ResultadoListagemProjetos:
        """Valida seguranca/ACL e delega a consulta paginada ao repositorio."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if espaco.tipo not in TIPOS_ESPACO_COM_PROJETOS:
            raise TipoEspacoNaoSuportadoError()

        return await self._projetos.listar_por_espaco(espaco.id, criterios)
