"""Adaptadores SQLAlchemy do bounded context Orcamentos (0050)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from neo.domain.orcamentos import (
    AgregadoLancamentos,
    CriteriosListagemLancamentos,
    Lancamento,
    LeitorDeProjetosParaOrcamentos,
    Mes,
    ProjetoResumoOrcamento,
    RepositorioDeOrcamentos,
    TipoLancamento,
    TotaisListagem,
)
from neo.infrastructure.db.models import LancamentoORM, OrcamentoProjetoORM, ProjetoORM


def _para_dominio(orm: LancamentoORM) -> Lancamento:
    return Lancamento(
        id=orm.id,
        espaco_id=orm.espaco_id,
        projeto_id=orm.projeto_id,
        criado_por_usuario_id=orm.criado_por_usuario_id,
        tipo=TipoLancamento(orm.tipo),
        valor_centavos=int(orm.valor_centavos),
        data=orm.data,
        descricao=orm.descricao,
        criado_em=orm.criado_em,
        atualizado_em=orm.atualizado_em,
        nome_projeto=orm.projeto.nome if orm.projeto is not None else None,
    )


class LeitorDeProjetosOrcamentosSQLAlchemy(LeitorDeProjetosParaOrcamentos):
    """ACL de leitura de Projetos para Orcamentos."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def obter_projeto(
        self, espaco_id: UUID, projeto_id: UUID
    ) -> ProjetoResumoOrcamento | None:
        async with self._session_factory() as session:
            stmt = select(ProjetoORM.id, ProjetoORM.nome, ProjetoORM.status).where(
                ProjetoORM.id == projeto_id, ProjetoORM.espaco_id == espaco_id
            )
            linha = (await session.execute(stmt)).one_or_none()
            if linha is None:
                return None
            return ProjetoResumoOrcamento(id=linha[0], nome=linha[1], status=linha[2])

    async def listar_projetos(self, espaco_id: UUID) -> list[ProjetoResumoOrcamento]:
        async with self._session_factory() as session:
            stmt = (
                select(ProjetoORM.id, ProjetoORM.nome, ProjetoORM.status)
                .where(ProjetoORM.espaco_id == espaco_id)
                .order_by(ProjetoORM.nome.asc(), ProjetoORM.id.asc())
            )
            linhas = (await session.execute(stmt)).all()
            return [ProjetoResumoOrcamento(id=r[0], nome=r[1], status=r[2]) for r in linhas]


class RepositorioDeOrcamentosSQLAlchemy(RepositorioDeOrcamentos):
    """Persistencia de Lancamentos e Tetos por Projeto."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def salvar(self, lancamento: Lancamento) -> None:
        async with self._session_factory() as session, session.begin():
            orm = (
                await session.execute(
                    select(LancamentoORM).where(LancamentoORM.id == lancamento.id)
                )
            ).scalar_one_or_none()
            if orm is None:
                orm = LancamentoORM(
                    id=lancamento.id,
                    espaco_id=lancamento.espaco_id,
                    criado_por_usuario_id=lancamento.criado_por_usuario_id,
                    criado_em=lancamento.criado_em,
                )
                session.add(orm)
            orm.projeto_id = lancamento.projeto_id
            orm.tipo = lancamento.tipo.value
            orm.valor_centavos = lancamento.valor_centavos
            orm.data = lancamento.data
            orm.descricao = lancamento.descricao
            orm.atualizado_em = lancamento.atualizado_em

    async def obter_por_id(self, espaco_id: UUID, lancamento_id: UUID) -> Lancamento | None:
        async with self._session_factory() as session:
            stmt = (
                select(LancamentoORM)
                .options(selectinload(LancamentoORM.projeto))
                .where(LancamentoORM.id == lancamento_id, LancamentoORM.espaco_id == espaco_id)
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            return _para_dominio(orm) if orm is not None else None

    async def listar(
        self, espaco_id: UUID, criterios: CriteriosListagemLancamentos
    ) -> tuple[list[Lancamento], int, TotaisListagem]:
        condicoes: list[sa.ColumnElement[bool]] = [LancamentoORM.espaco_id == espaco_id]
        if criterios.tipo is not None:
            condicoes.append(LancamentoORM.tipo == criterios.tipo.value)
        if criterios.projeto_id is not None:
            condicoes.append(LancamentoORM.projeto_id == criterios.projeto_id)
        if criterios.mes is not None:
            condicoes.append(LancamentoORM.data >= criterios.mes.primeiro_dia())
            condicoes.append(LancamentoORM.data < criterios.mes.proximo().primeiro_dia())
        if criterios.busca:
            condicoes.append(LancamentoORM.descricao.ilike(f"%{criterios.busca}%"))

        async with self._session_factory() as session:
            total = int(
                (
                    await session.execute(select(func.count(LancamentoORM.id)).where(*condicoes))
                ).scalar_one()
            )
            linhas_soma = (
                await session.execute(
                    select(LancamentoORM.tipo, func.sum(LancamentoORM.valor_centavos))
                    .where(*condicoes)
                    .group_by(LancamentoORM.tipo)
                )
            ).all()
            soma_por_tipo = {linha[0]: linha[1] for linha in linhas_soma}
            stmt = (
                select(LancamentoORM)
                .options(selectinload(LancamentoORM.projeto))
                .where(*condicoes)
                .order_by(
                    LancamentoORM.data.desc(), LancamentoORM.criado_em.desc(), LancamentoORM.id
                )
                .offset((criterios.pagina - 1) * criterios.tamanho_pagina)
                .limit(criterios.tamanho_pagina)
            )
            orms = (await session.execute(stmt)).scalars().all()
        totais = TotaisListagem(
            receitas_centavos=int(soma_por_tipo.get("receita") or 0),
            despesas_centavos=int(soma_por_tipo.get("despesa") or 0),
        )
        return [_para_dominio(o) for o in orms], total, totais

    async def excluir(self, espaco_id: UUID, lancamento_id: UUID) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                delete(LancamentoORM).where(
                    LancamentoORM.id == lancamento_id, LancamentoORM.espaco_id == espaco_id
                )
            )

    async def agregar(
        self, espaco_id: UUID, *, desde: Mes | None = None, ate: Mes | None = None
    ) -> list[AgregadoLancamentos]:
        ano = sa.extract("year", LancamentoORM.data)
        mes = sa.extract("month", LancamentoORM.data)
        condicoes: list[sa.ColumnElement[bool]] = [LancamentoORM.espaco_id == espaco_id]
        if desde is not None:
            condicoes.append(LancamentoORM.data >= desde.primeiro_dia())
        if ate is not None:
            condicoes.append(LancamentoORM.data < ate.proximo().primeiro_dia())
        stmt = (
            select(
                LancamentoORM.projeto_id,
                ano,
                mes,
                LancamentoORM.tipo,
                func.sum(LancamentoORM.valor_centavos),
            )
            .where(*condicoes)
            .group_by(LancamentoORM.projeto_id, ano, mes, LancamentoORM.tipo)
        )
        async with self._session_factory() as session:
            linhas = (await session.execute(stmt)).all()
        return [
            AgregadoLancamentos(
                projeto_id=r[0],
                mes=Mes(int(r[1]), int(r[2])),
                tipo=r[3],
                total_centavos=int(r[4]),
            )
            for r in linhas
        ]

    async def obter_tetos(self, espaco_id: UUID) -> dict[UUID, int]:
        async with self._session_factory() as session:
            stmt = (
                select(OrcamentoProjetoORM.projeto_id, OrcamentoProjetoORM.valor_planejado_centavos)
                .join(ProjetoORM, ProjetoORM.id == OrcamentoProjetoORM.projeto_id)
                .where(ProjetoORM.espaco_id == espaco_id)
            )
            return {r[0]: int(r[1]) for r in (await session.execute(stmt)).all()}

    async def definir_teto(self, projeto_id: UUID, valor_centavos: int | None) -> None:
        async with self._session_factory() as session, session.begin():
            orm = (
                await session.execute(
                    select(OrcamentoProjetoORM).where(OrcamentoProjetoORM.projeto_id == projeto_id)
                )
            ).scalar_one_or_none()
            if valor_centavos is None:
                if orm is not None:
                    await session.delete(orm)
                return
            agora = datetime.now(UTC)
            if orm is None:
                session.add(
                    OrcamentoProjetoORM(
                        projeto_id=projeto_id,
                        valor_planejado_centavos=valor_centavos,
                        atualizado_em=agora,
                    )
                )
            else:
                orm.valor_planejado_centavos = valor_centavos
                orm.atualizado_em = agora
