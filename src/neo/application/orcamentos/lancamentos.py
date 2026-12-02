"""Casos de uso de Lancamentos: criar, editar, excluir e listar."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from neo.application.identidade.obter_ou_criar_usuario import ObterOuCriarUsuario
from neo.application.orcamentos.acesso import resolver_acesso
from neo.domain.identidade import IdentidadeExterna
from neo.domain.orcamentos import (
    CriteriosListagemLancamentos,
    Lancamento,
    LancamentoNaoEncontradoError,
    LeitorDeProjetosParaOrcamentos,
    Mes,
    RepositorioDeOrcamentos,
    TipoLancamento,
    TotaisListagem,
)
from neo.domain.projetos import LeitorDeEspacoParaProjetos, ProjetoNaoEncontradoError

logger = logging.getLogger("neo.application.orcamentos")


@dataclass(frozen=True)
class EntradaLancamento:
    """Dados de criacao ou substituicao de um Lancamento."""

    espaco_id: UUID
    tipo: str
    valor_centavos: int
    data: date
    descricao: str
    projeto_id: UUID | None = None


@dataclass(frozen=True)
class EntradaListarLancamentos:
    """Filtros da listagem."""

    espaco_id: UUID
    tipo: str | None = None
    projeto_id: UUID | None = None
    mes: str | None = None
    busca: str | None = None
    pagina: int = 1
    tamanho_pagina: int = 20


@dataclass(frozen=True)
class ListaLancamentos:
    """Pagina de lancamentos com totais do filtro."""

    itens: list[Lancamento]
    total: int
    pagina: int
    tamanho_pagina: int
    paginas: int
    totais: TotaisListagem


class _CasoBase:
    def __init__(
        self,
        repositorio: RepositorioDeOrcamentos,
        leitor_espaco: LeitorDeEspacoParaProjetos,
        leitor_projetos: LeitorDeProjetosParaOrcamentos,
        obter_ou_criar: ObterOuCriarUsuario,
    ) -> None:
        self._repo = repositorio
        self._leitor_espaco = leitor_espaco
        self._leitor_projetos = leitor_projetos
        self._obter_ou_criar = obter_ou_criar

    async def _nome_do_projeto(self, espaco_id: UUID, projeto_id: UUID | None) -> str | None:
        if projeto_id is None:
            return None
        projeto = await self._leitor_projetos.obter_projeto(espaco_id, projeto_id)
        if projeto is None:
            raise ProjetoNaoEncontradoError()
        return projeto.nome


class CriarLancamento(_CasoBase):
    """Cria um Lancamento no Espaco Trabalho."""

    async def executar(
        self, identidade: IdentidadeExterna, entrada: EntradaLancamento
    ) -> Lancamento:
        acesso = await resolver_acesso(
            self._obter_ou_criar, self._leitor_espaco, identidade, entrada.espaco_id
        )
        nome = await self._nome_do_projeto(entrada.espaco_id, entrada.projeto_id)
        lancamento = Lancamento.criar(
            espaco_id=entrada.espaco_id,
            criado_por_usuario_id=acesso.usuario_id,
            tipo=TipoLancamento.parse(entrada.tipo),
            valor_centavos=entrada.valor_centavos,
            data=entrada.data,
            descricao=entrada.descricao,
            projeto_id=entrada.projeto_id,
        )
        lancamento.nome_projeto = nome
        await self._repo.salvar(lancamento)
        logger.info(
            "evento=LancamentoCriado usuario_id=%s espaco_id=%s lancamento_id=%s tipo=%s",
            acesso.usuario_id,
            entrada.espaco_id,
            lancamento.id,
            lancamento.tipo.value,
        )
        return lancamento


class EditarLancamento(_CasoBase):
    """Substitui os dados editaveis de um Lancamento."""

    async def executar(
        self,
        identidade: IdentidadeExterna,
        lancamento_id: UUID,
        entrada: EntradaLancamento,
    ) -> Lancamento:
        await resolver_acesso(
            self._obter_ou_criar, self._leitor_espaco, identidade, entrada.espaco_id
        )
        lancamento = await self._repo.obter_por_id(entrada.espaco_id, lancamento_id)
        if lancamento is None:
            raise LancamentoNaoEncontradoError()
        nome = await self._nome_do_projeto(entrada.espaco_id, entrada.projeto_id)
        lancamento.atualizar(
            tipo=TipoLancamento.parse(entrada.tipo),
            valor_centavos=entrada.valor_centavos,
            data=entrada.data,
            descricao=entrada.descricao,
            projeto_id=entrada.projeto_id,
        )
        lancamento.nome_projeto = nome
        await self._repo.salvar(lancamento)
        return lancamento


class ExcluirLancamento(_CasoBase):
    """Remove um Lancamento."""

    async def executar(
        self, identidade: IdentidadeExterna, espaco_id: UUID, lancamento_id: UUID
    ) -> None:
        await resolver_acesso(self._obter_ou_criar, self._leitor_espaco, identidade, espaco_id)
        if await self._repo.obter_por_id(espaco_id, lancamento_id) is None:
            raise LancamentoNaoEncontradoError()
        await self._repo.excluir(espaco_id, lancamento_id)


class ListarLancamentos(_CasoBase):
    """Lista Lancamentos com filtros, paginacao e totais."""

    async def executar(
        self, identidade: IdentidadeExterna, entrada: EntradaListarLancamentos
    ) -> ListaLancamentos:
        await resolver_acesso(
            self._obter_ou_criar, self._leitor_espaco, identidade, entrada.espaco_id
        )
        if entrada.projeto_id is not None:
            await self._nome_do_projeto(entrada.espaco_id, entrada.projeto_id)
        criterios = CriteriosListagemLancamentos(
            tipo=TipoLancamento.parse(entrada.tipo) if entrada.tipo else None,
            projeto_id=entrada.projeto_id,
            mes=Mes.parse(entrada.mes) if entrada.mes else None,
            busca=entrada.busca.strip() if entrada.busca and entrada.busca.strip() else None,
            pagina=entrada.pagina,
            tamanho_pagina=entrada.tamanho_pagina,
        )
        itens, total, totais = await self._repo.listar(entrada.espaco_id, criterios)
        return ListaLancamentos(
            itens=itens,
            total=total,
            pagina=entrada.pagina,
            tamanho_pagina=entrada.tamanho_pagina,
            paginas=math.ceil(total / entrada.tamanho_pagina) if total else 1,
            totais=totais,
        )
