"""Caso de uso: Listar tarefas paginadas do Espaco ou de um Projeto especifico."""

from __future__ import annotations

import math

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.tarefas.dtos import (
    EntradaListarTarefas,
    RespostaListaTarefas,
    RespostaTarefa,
)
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
from neo.domain.tarefas.value_objects import (
    CampoOrdenacaoTarefa,
    CriteriosListagemTarefas,
    DirecaoOrdenacao,
    PrioridadeTarefa,
    StatusTarefa,
    hoje_oficial,
)


class ListarTarefas:
    """Consulta tarefas paginadas com filtros deterministas e indicadores."""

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
        entrada: EntradaListarTarefas,
    ) -> RespostaListaTarefas:
        """Executa a busca paginada e calcula indicadores consolidados."""
        usuario = await self._obter_ou_criar.executar(identidade)
        if not usuario.primeiro_acesso_concluido:
            raise PrimeiroAcessoPendenteError()

        espaco = await self._leitor_espaco.obter_espaco_do_usuario(
            entrada.espaco_id,
            usuario.id,
        )
        if espaco is None:
            raise EspacoNaoEncontradoError()

        if entrada.projeto_id is not None:
            projeto = await self._leitor_projetos.obter_projeto_para_tarefas(
                entrada.espaco_id,
                entrada.projeto_id,
            )
            if projeto is None:
                raise ProjetoNaoEncontradoError()

        criterios = CriteriosListagemTarefas(
            busca=entrada.busca,
            projeto_id=entrada.projeto_id,
            epico_id=entrada.epico_id,
            apenas_com_prazo=entrada.apenas_com_prazo,
            status=StatusTarefa.parse(entrada.status) if entrada.status else None,
            prioridade=PrioridadeTarefa.parse(entrada.prioridade) if entrada.prioridade else None,
            ordenar_por=CampoOrdenacaoTarefa.parse(entrada.ordenar_por),
            ordem=DirecaoOrdenacao.parse(entrada.ordem),
            pagina=entrada.pagina,
            tamanho_pagina=entrada.tamanho_pagina,
        )

        itens_entidade, total = await self._tarefas.listar(entrada.espaco_id, criterios)
        data_ref = hoje_oficial()
        itens_dto = [RespostaTarefa.de_entidade(t, data_ref) for t in itens_entidade]

        indicadores = await self._tarefas.obter_indicadores(
            entrada.espaco_id,
            projeto_id=entrada.projeto_id,
            data_referencia=data_ref,
        )

        paginas = math.ceil(total / entrada.tamanho_pagina) if total > 0 else 1

        return RespostaListaTarefas(
            itens=itens_dto,
            total=total,
            pagina=entrada.pagina,
            tamanho_pagina=entrada.tamanho_pagina,
            paginas=paginas,
            indicadores=indicadores,
        )
