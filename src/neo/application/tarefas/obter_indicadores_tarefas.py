"""Caso de uso: Obter indicadores estatisticos de tarefas do Espaco ou Projeto."""

from __future__ import annotations

from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.domain.identidade import IdentidadeExterna, PrimeiroAcessoPendenteError
from neo.domain.projetos import (
    EspacoNaoEncontradoError,
    LeitorDeEspacoParaProjetos,
    ProjetoNaoEncontradoError,
)
from neo.domain.tarefas.ports import (
    LeitorDeProjetosParaTarefas,
    RepositorioDeTarefas,
)
from neo.domain.tarefas.value_objects import IndicadoresTarefas, hoje_oficial


class ObterIndicadoresTarefas:
    """Calcula indicadores reais no fuso America/Sao_Paulo."""

    def __init__(
        self,
        tarefas: RepositorioDeTarefas,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaTarefas,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._tarefas = tarefas
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def executar(
        self,
        identidade: IdentidadeExterna,
        espaco_id: UUID,
        projeto_id: UUID | None = None,
    ) -> IndicadoresTarefas:
        """Executa o calculo de indicadores."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(espaco_id, usuario.id)
        if espaco is None:
            raise EspacoNaoEncontradoError()

        if projeto_id is not None:
            projeto = await self._leitor_projetos.obter_projeto_para_tarefas(espaco_id, projeto_id)
            if projeto is None:
                raise ProjetoNaoEncontradoError()

        return await self._tarefas.obter_indicadores(
            espaco_id,
            projeto_id=projeto_id,
            data_referencia=hoje_oficial(),
        )
