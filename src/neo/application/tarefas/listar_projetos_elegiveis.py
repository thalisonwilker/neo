"""Caso de uso: Listar Projetos elegiveis a receber Tarefas no Espaco."""

from __future__ import annotations

from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    espaco_suporta_projetos,
)
from neo.domain.tarefas.ports import LeitorDeProjetosParaTarefas, ProjetoResumoTarefas


class ListarProjetosElegiveis:
    """Lista projetos elegiveis; Espacos sem Projetos (Estudos, Hobbies) retornam lista vazia."""

    def __init__(
        self,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        espaco_id: UUID,
    ) -> list[ProjetoResumoTarefas]:
        """Retorna os projetos do Espaco que aceitam novas tarefas."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()
        if not espaco_suporta_projetos(espaco.tipo):
            return []
        return await self._leitor_projetos.listar_projetos_elegiveis(espaco_id)
