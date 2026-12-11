"""Implementacoes SQLAlchemy das portas de persistencia de Identidade."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, cast
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy import CursorResult, case, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from neo.domain.epicos import Epico, RepositorioDeEpicos, StatusEpico
from neo.domain.identidade import (
    Email,
    Espaco,
    FinalidadeDoToken,
    MetaSemanal,
    NomeDeExibicao,
    NomeDoEspaco,
    PrimeiroAcessoJaConcluidoError,
    TipoEspaco,
    Usuario,
)
from neo.domain.projetos import (
    STATUS_PROJETO_ATIVOS,
    CampoOrdenacaoProjeto,
    ChaveIdempotencia,
    ChaveIdempotenciaConflitanteError,
    CicloVidaProjeto,
    ConfiguracaoDeProjeto,
    ConfiguracaoDeProjetosDoEspaco,
    CriteriosListagemProjetos,
    DescricaoDoProjeto,
    DirecaoOrdenacao,
    EstimativaHoras,
    MetaSemanalProjeto,
    MetodologiaProjeto,
    NomeDoProjeto,
    ObjetivoDoProjeto,
    PadroesNovosProjetos,
    PoliticaAlertasPrazo,
    PoliticaArquivamento,
    PoliticaCargaHoraria,
    PoliticaVisibilidadeListagem,
    PrioridadeProjeto,
    Projeto,
    RecursosModularesPadrao,
    ResultadoListagemProjetos,
    ResumoEspacoProprietario,
    StatusProjeto,
    TipoProjeto,
)
from neo.domain.reunioes import (
    RepositorioDeReunioes,
    Reuniao,
    StatusReuniao,
)
from neo.domain.tarefas import (
    CampoOrdenacaoTarefa,
    CriteriosListagemTarefas,
    IndicadoresTarefas,
    LeitorDeProjetosParaTarefas,
    PrioridadeTarefa,
    ProjetoResumoTarefas,
    RepositorioDeTarefas,
    StatusTarefa,
    Tarefa,
    hoje_oficial,
)
from neo.domain.tarefas import (
    DirecaoOrdenacao as DirecaoOrdenacaoTarefa,
)
from neo.infrastructure.db.models import (
    EpicoORM,
    EspacoORM,
    EspacoProjetosConfiguracaoORM,
    ProjetoConfiguracaoORM,
    ProjetoORM,
    ReuniaoORM,
    SessaoORM,
    TarefaORM,
    TentativaORM,
    TokenDeContaORM,
    UsuarioORM,
)


def _garantir_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def _espaco_para_dominio(orm: EspacoORM, projetos_ativos: int = 0) -> Espaco:
    return Espaco(
        id=orm.id,
        usuario_id=orm.usuario_id,
        nome=NomeDoEspaco(orm.nome),
        tipo=TipoEspaco(orm.tipo),
        criado_em=_garantir_utc(orm.criado_em),
        meta_semanal=MetaSemanal(orm.meta_semanal),
        agentes_sugeridos=orm.agentes_sugeridos,
        projetos_ativos=projetos_ativos,
    )


def _espaco_para_orm(espaco: Espaco) -> EspacoORM:
    return EspacoORM(
        id=espaco.id,
        usuario_id=espaco.usuario_id,
        nome=espaco.nome.valor,
        tipo=espaco.tipo.value,
        criado_em=espaco.criado_em,
        meta_semanal=espaco.meta_semanal.valor,
        agentes_sugeridos=espaco.agentes_sugeridos,
    )


def _usuario_para_dominio(
    orm: UsuarioORM,
    contagem_projetos_ativos: dict[UUID, int] | None = None,
) -> Usuario:
    contagens = contagem_projetos_ativos or {}
    return Usuario(
        id=orm.id,
        email=Email(orm.email),
        senha_hash=orm.senha_hash,
        email_confirmado_em=(
            _garantir_utc(orm.email_confirmado_em) if orm.email_confirmado_em is not None else None
        ),
        nome_exibicao=(
            NomeDeExibicao(orm.nome_exibicao) if orm.nome_exibicao is not None else None
        ),
        primeiro_acesso_em=(
            _garantir_utc(orm.primeiro_acesso_em) if orm.primeiro_acesso_em is not None else None
        ),
        criado_em=_garantir_utc(orm.criado_em),
        espacos=[_espaco_para_dominio(e, contagens.get(e.id, 0)) for e in orm.espacos],
    )


_STATUS_ATIVOS_SQL = tuple(status.value for status in STATUS_PROJETO_ATIVOS)


class RepositorioDeUsuariosSQLAlchemy:
    """Repositorio de Usuarios persistido em banco relacional via SQLAlchemy async."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def buscar_por_id(self, usuario_id: UUID) -> Usuario | None:
        """Busca Usuario carregando Espacos e contagem real de projetos."""
        return await self._buscar(UsuarioORM.id == usuario_id)

    async def buscar_por_email(self, email: Email) -> Usuario | None:
        """Busca Usuario pelo e-mail normalizado."""
        return await self._buscar(UsuarioORM.email == email.valor)

    async def definir_senha(self, usuario_id: UUID, senha_hash: str) -> None:
        """Substitui o hash da senha."""
        async with self._session_factory() as session, session.begin():
            await session.execute(
                update(UsuarioORM).where(UsuarioORM.id == usuario_id).values(senha_hash=senha_hash)
            )

    async def confirmar_email(self, usuario_id: UUID, agora: datetime) -> None:
        """Marca o e-mail como confirmado, preservando a primeira confirmacao."""
        async with self._session_factory() as session, session.begin():
            await session.execute(
                update(UsuarioORM)
                .where(UsuarioORM.id == usuario_id, UsuarioORM.email_confirmado_em.is_(None))
                .values(email_confirmado_em=agora)
            )

    async def _buscar(self, criterio: sa.ColumnElement[bool]) -> Usuario | None:
        async with self._session_factory() as session:
            stmt = select(UsuarioORM).options(selectinload(UsuarioORM.espacos)).where(criterio)
            orm = (await session.execute(stmt)).scalar_one_or_none()
            if orm is None:
                return None
            contagens: dict[UUID, int] = {}
            espaco_ids = [espaco.id for espaco in orm.espacos]
            if espaco_ids:
                stmt_contagem = (
                    select(ProjetoORM.espaco_id, func.count(ProjetoORM.id))
                    .where(
                        ProjetoORM.espaco_id.in_(espaco_ids),
                        ProjetoORM.status.in_(_STATUS_ATIVOS_SQL),
                    )
                    .group_by(ProjetoORM.espaco_id)
                )
                linhas = (await session.execute(stmt_contagem)).all()
                contagens = {espaco_id: int(total) for espaco_id, total in linhas}
            return _usuario_para_dominio(orm, contagens)

    async def criar_ou_obter_existente(self, usuario: Usuario) -> tuple[Usuario, bool]:
        """Persiste novo Usuario ou devolve o existente em caso de corrida paralela."""
        orm = UsuarioORM(
            id=usuario.id,
            email=usuario.email.valor,
            senha_hash=usuario.senha_hash,
            email_confirmado_em=usuario.email_confirmado_em,
            nome_exibicao=usuario.nome_exibicao.valor if usuario.nome_exibicao else None,
            primeiro_acesso_em=usuario.primeiro_acesso_em,
            criado_em=usuario.criado_em,
        )
        try:
            async with self._session_factory() as session, session.begin():
                session.add(orm)
            return usuario, True
        except IntegrityError:
            existente = await self.buscar_por_email(usuario.email)
            if existente is not None:
                return existente, False
            raise

    async def salvar_primeiro_acesso(self, usuario: Usuario, espaco: Espaco) -> Usuario:
        """Atualiza Usuario e cria o primeiro Espaco em uma unica transacao atomica."""
        if usuario.nome_exibicao is None or usuario.primeiro_acesso_em is None:
            raise ValueError("Usuario precisa estar com primeiro acesso preenchido para salvar.")

        async with self._session_factory() as session, session.begin():
            stmt_update = (
                update(UsuarioORM)
                .where(
                    UsuarioORM.id == usuario.id,
                    UsuarioORM.primeiro_acesso_em.is_(None),
                )
                .values(
                    nome_exibicao=usuario.nome_exibicao.valor,
                    primeiro_acesso_em=usuario.primeiro_acesso_em,
                )
            )
            resultado = cast(CursorResult[Any], await session.execute(stmt_update))
            if (resultado.rowcount or 0) == 0:
                raise PrimeiroAcessoJaConcluidoError()

            session.add(_espaco_para_orm(espaco))

        atualizado = await self.buscar_por_id(usuario.id)
        if atualizado is None:
            raise RuntimeError("Usuario nao encontrado apos gravacao do primeiro acesso.")
        return atualizado

    async def adicionar_espaco(self, espaco: Espaco) -> None:
        """Grava um novo Espaco do Usuario numa transacao (0040)."""
        async with self._session_factory() as session, session.begin():
            session.add(_espaco_para_orm(espaco))


class RepositorioDeSessoesSQLAlchemy:
    """Sessoes persistidas por hash de token."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def criar(self, token_hash: str, usuario_id: UUID, expira_em: datetime) -> None:
        async with self._session_factory() as session, session.begin():
            session.add(
                SessaoORM(token_hash=token_hash, usuario_id=usuario_id, expira_em=expira_em)
            )

    async def usuario_da_sessao(self, token_hash: str, agora: datetime) -> UUID | None:
        async with self._session_factory() as session:
            stmt = select(SessaoORM.usuario_id).where(
                SessaoORM.token_hash == token_hash, SessaoORM.expira_em > agora
            )
            return (await session.execute(stmt)).scalar_one_or_none()

    async def revogar(self, token_hash: str) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(delete(SessaoORM).where(SessaoORM.token_hash == token_hash))

    async def revogar_do_usuario(self, usuario_id: UUID, *, exceto_hash: str | None = None) -> None:
        stmt = delete(SessaoORM).where(SessaoORM.usuario_id == usuario_id)
        if exceto_hash is not None:
            stmt = stmt.where(SessaoORM.token_hash != exceto_hash)
        async with self._session_factory() as session, session.begin():
            await session.execute(stmt)


class RepositorioDeTokensDeContaSQLAlchemy:
    """Tokens de conta de uso unico."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def criar(
        self,
        token_hash: str,
        usuario_id: UUID,
        finalidade: FinalidadeDoToken,
        expira_em: datetime,
    ) -> None:
        async with self._session_factory() as session, session.begin():
            session.add(
                TokenDeContaORM(
                    token_hash=token_hash,
                    usuario_id=usuario_id,
                    finalidade=finalidade.value,
                    expira_em=expira_em,
                )
            )

    async def consultar(
        self, token_hash: str, finalidade: FinalidadeDoToken, agora: datetime
    ) -> UUID | None:
        stmt = select(TokenDeContaORM.usuario_id).where(
            TokenDeContaORM.token_hash == token_hash,
            TokenDeContaORM.finalidade == finalidade.value,
            TokenDeContaORM.expira_em > agora,
        )
        async with self._session_factory() as session:
            return (await session.execute(stmt)).scalar_one_or_none()

    async def consumir(
        self, token_hash: str, finalidade: FinalidadeDoToken, agora: datetime
    ) -> UUID | None:
        # DELETE ... RETURNING: dois pedidos simultaneos nao gastam o mesmo link.
        stmt = (
            delete(TokenDeContaORM)
            .where(
                TokenDeContaORM.token_hash == token_hash,
                TokenDeContaORM.finalidade == finalidade.value,
                TokenDeContaORM.expira_em > agora,
            )
            .returning(TokenDeContaORM.usuario_id)
        )
        async with self._session_factory() as session, session.begin():
            return (await session.execute(stmt)).scalar_one_or_none()

    async def invalidar_do_usuario(self, usuario_id: UUID) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                delete(TokenDeContaORM).where(TokenDeContaORM.usuario_id == usuario_id)
            )


class RepositorioDeTentativasSQLAlchemy:
    """Limite de tentativas por chave, em janela deslizante."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def registrar_e_contar(self, chave: str, agora: datetime, desde: datetime) -> int:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                delete(TentativaORM).where(TentativaORM.chave == chave, TentativaORM.em <= desde)
            )
            session.add(TentativaORM(id=uuid4(), chave=chave, em=agora))
            await session.flush()
            stmt = select(func.count(TentativaORM.id)).where(TentativaORM.chave == chave)
            return int((await session.execute(stmt)).scalar_one())

    async def limpar(self, chave: str) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(delete(TentativaORM).where(TentativaORM.chave == chave))


def _projeto_para_dominio(orm: ProjetoORM) -> Projeto:
    cfg = orm.configuracao
    return Projeto(
        id=orm.id,
        espaco_id=orm.espaco_id,
        criado_por_usuario_id=orm.criado_por_usuario_id,
        nome=NomeDoProjeto(orm.nome),
        descricao=(DescricaoDoProjeto(orm.descricao) if orm.descricao is not None else None),
        objetivo=ObjetivoDoProjeto(orm.objetivo) if orm.objetivo is not None else None,
        tipo=TipoProjeto(orm.tipo),
        ciclo_vida=CicloVidaProjeto(orm.ciclo_vida),
        status=StatusProjeto(orm.status),
        prioridade=PrioridadeProjeto(orm.prioridade),
        metodologia=MetodologiaProjeto(orm.metodologia),
        data_inicio=orm.data_inicio,
        prazo_final=orm.prazo_final,
        data_encerramento=(
            _garantir_utc(orm.data_encerramento) if orm.data_encerramento is not None else None
        ),
        estimativa_horas=(
            EstimativaHoras(Decimal(orm.estimativa_horas))
            if orm.estimativa_horas is not None
            else None
        ),
        meta_semanal_horas=(
            MetaSemanalProjeto(Decimal(orm.meta_semanal_horas))
            if orm.meta_semanal_horas is not None
            else None
        ),
        configuracao=ConfiguracaoDeProjeto(
            projeto_id=cfg.projeto_id,
            criado_em=_garantir_utc(cfg.criado_em),
            atualizado_em=_garantir_utc(cfg.atualizado_em),
            tarefas=cfg.tarefas,
            epicos=cfg.epicos,
            roadmap=cfg.roadmap,
            controle_horas=cfg.controle_horas,
            documentacao=cfg.documentacao,
            controle_financeiro=cfg.controle_financeiro,
            git_deploys=cfg.git_deploys,
            agentes_skills=cfg.agentes_skills,
            workflows_automacoes=cfg.workflows_automacoes,
        ),
        criado_em=_garantir_utc(orm.criado_em),
        atualizado_em=_garantir_utc(orm.atualizado_em),
        chave_idempotencia=(
            ChaveIdempotencia(orm.chave_idempotencia)
            if orm.chave_idempotencia is not None
            else None
        ),
        hash_idempotencia=orm.hash_idempotencia,
    )


def _projeto_para_orm(projeto: Projeto) -> tuple[ProjetoORM, ProjetoConfiguracaoORM]:
    cfg = projeto.configuracao
    projeto_orm = ProjetoORM(
        id=projeto.id,
        espaco_id=projeto.espaco_id,
        criado_por_usuario_id=projeto.criado_por_usuario_id,
        chave_idempotencia=(
            projeto.chave_idempotencia.valor if projeto.chave_idempotencia is not None else None
        ),
        hash_idempotencia=projeto.hash_idempotencia,
        nome=projeto.nome.valor,
        descricao=projeto.descricao.valor if projeto.descricao is not None else None,
        objetivo=projeto.objetivo.valor if projeto.objetivo is not None else None,
        tipo=projeto.tipo.value,
        ciclo_vida=projeto.ciclo_vida.value,
        status=projeto.status.value,
        prioridade=projeto.prioridade.value,
        metodologia=projeto.metodologia.value,
        data_inicio=projeto.data_inicio,
        prazo_final=projeto.prazo_final,
        data_encerramento=projeto.data_encerramento,
        estimativa_horas=(
            projeto.estimativa_horas.valor if projeto.estimativa_horas is not None else None
        ),
        meta_semanal_horas=(
            projeto.meta_semanal_horas.valor if projeto.meta_semanal_horas is not None else None
        ),
        criado_em=projeto.criado_em,
        atualizado_em=projeto.atualizado_em,
    )
    config_orm = ProjetoConfiguracaoORM(
        projeto_id=projeto.id,
        tarefas=cfg.tarefas,
        epicos=cfg.epicos,
        roadmap=cfg.roadmap,
        controle_horas=cfg.controle_horas,
        documentacao=cfg.documentacao,
        controle_financeiro=cfg.controle_financeiro,
        git_deploys=cfg.git_deploys,
        agentes_skills=cfg.agentes_skills,
        workflows_automacoes=cfg.workflows_automacoes,
        criado_em=cfg.criado_em,
        atualizado_em=cfg.atualizado_em,
    )
    return projeto_orm, config_orm


class LeitorDeEspacoSQLAlchemy:
    """Adapter ACL consultando propriedade e tipo do Espaco na tabela `espacos` (0044)."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def obter_espaco_do_usuario(
        self,
        espaco_id: UUID,
        usuario_id: UUID,
    ) -> ResumoEspacoProprietario | None:
        """Retorna visao minima do Espaco somente se pertencer ao Usuario informado."""
        async with self._session_factory() as session:
            stmt = select(
                EspacoORM.id,
                EspacoORM.usuario_id,
                EspacoORM.tipo,
                EspacoORM.meta_semanal,
            ).where(
                EspacoORM.id == espaco_id,
                EspacoORM.usuario_id == usuario_id,
            )
            linha = (await session.execute(stmt)).one_or_none()
            if linha is None:
                return None
            meta_semanal = int(linha[3]) if linha[3] is not None else 30
            return ResumoEspacoProprietario(
                id=linha[0],
                usuario_id=linha[1],
                tipo=linha[2],
                meta_semanal=meta_semanal,
            )


class RepositorioDeProjetosSQLAlchemy:
    """Repositorio transacional de Projetos e Configuracao 1:1 (0044)."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def criar_com_configuracao(self, projeto: Projeto) -> tuple[Projeto, bool]:
        """Persiste Projeto + ConfiguracaoDeProjeto numa unica transacao atomica."""
        projeto_orm, config_orm = _projeto_para_orm(projeto)
        try:
            async with self._session_factory() as session, session.begin():
                session.add(projeto_orm)
                await session.flush()
                session.add(config_orm)
            return projeto, True
        except IntegrityError:
            if projeto.chave_idempotencia is not None:
                existente = await self.buscar_por_chave_idempotencia(
                    projeto.espaco_id,
                    projeto.chave_idempotencia,
                )
                if existente is not None:
                    if existente.hash_idempotencia == projeto.hash_idempotencia:
                        return existente, False
                    raise ChaveIdempotenciaConflitanteError() from None
            raise

    async def buscar_por_id_no_espaco(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> Projeto | None:
        """Retorna Projeto carregado com sua ConfiguracaoDeProjeto se pertencer ao Espaco."""
        async with self._session_factory() as session:
            stmt = (
                select(ProjetoORM)
                .options(selectinload(ProjetoORM.configuracao))
                .where(ProjetoORM.id == projeto_id, ProjetoORM.espaco_id == espaco_id)
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            return _projeto_para_dominio(orm) if orm is not None else None

    async def buscar_por_chave_idempotencia(
        self,
        espaco_id: UUID,
        chave: ChaveIdempotencia,
    ) -> Projeto | None:
        """Consulta Projeto ja gravado pela chave de idempotencia no Espaco."""
        async with self._session_factory() as session:
            stmt = (
                select(ProjetoORM)
                .options(selectinload(ProjetoORM.configuracao))
                .where(
                    ProjetoORM.espaco_id == espaco_id,
                    ProjetoORM.chave_idempotencia == chave.valor,
                )
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            return _projeto_para_dominio(orm) if orm is not None else None

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        criterios: CriteriosListagemProjetos,
    ) -> ResultadoListagemProjetos:
        """Consulta paginada com contadores (total, filtrado, ativos) e ordenacao deterministica."""
        async with self._session_factory() as session:
            stmt_contadores = select(
                func.count(ProjetoORM.id).label("total_geral"),
                func.sum(
                    case(
                        (
                            ProjetoORM.status.in_([s.value for s in STATUS_PROJETO_ATIVOS]),
                            1,
                        ),
                        else_=0,
                    )
                ).label("total_ativos"),
            ).where(ProjetoORM.espaco_id == espaco_id)
            res_cont = (await session.execute(stmt_contadores)).one()
            total_geral = int(res_cont.total_geral or 0)
            total_ativos = int(res_cont.total_ativos or 0)

            filtros = [ProjetoORM.espaco_id == espaco_id]
            possui_filtros_extras = False

            if criterios.busca:
                termo = f"%{criterios.busca}%"
                filtros.append(ProjetoORM.nome.ilike(termo))
                possui_filtros_extras = True
            if criterios.status:
                filtros.append(ProjetoORM.status == criterios.status.value)
                possui_filtros_extras = True
            if criterios.tipo:
                filtros.append(ProjetoORM.tipo == criterios.tipo.value)
                possui_filtros_extras = True

            if not possui_filtros_extras:
                total_filtrado = total_geral
            else:
                stmt_total_filtrado = select(func.count(ProjetoORM.id)).where(*filtros)
                total_filtrado = int((await session.execute(stmt_total_filtrado)).scalar() or 0)

            coluna_map = {
                CampoOrdenacaoProjeto.NOME: ProjetoORM.nome,
                CampoOrdenacaoProjeto.CRIADO_EM: ProjetoORM.criado_em,
                CampoOrdenacaoProjeto.ATUALIZADO_EM: ProjetoORM.atualizado_em,
            }
            coluna_ord = coluna_map.get(criterios.ordenar_por, ProjetoORM.atualizado_em)

            offset = (criterios.pagina - 1) * criterios.tamanho_pagina
            stmt_base = (
                select(ProjetoORM).options(selectinload(ProjetoORM.configuracao)).where(*filtros)
            )

            if criterios.ordem is DirecaoOrdenacao.ASC:
                stmt_itens = (
                    stmt_base.order_by(coluna_ord.asc(), ProjetoORM.id.asc())
                    .offset(offset)
                    .limit(criterios.tamanho_pagina)
                )
            else:
                stmt_itens = (
                    stmt_base.order_by(coluna_ord.desc(), ProjetoORM.id.desc())
                    .offset(offset)
                    .limit(criterios.tamanho_pagina)
                )

            orms = (await session.execute(stmt_itens)).scalars().all()
            itens = tuple(_projeto_para_dominio(orm) for orm in orms)

            return ResultadoListagemProjetos(
                itens=itens,
                total_geral=total_geral,
                total_filtrado=total_filtrado,
                total_ativos=total_ativos,
                pagina=criterios.pagina,
                tamanho_pagina=criterios.tamanho_pagina,
            )


def _configuracao_espaco_para_dominio(
    orm: EspacoProjetosConfiguracaoORM,
) -> ConfiguracaoDeProjetosDoEspaco:
    status_padrao = tuple(
        StatusProjeto(s.strip()) for s in orm.visibilidade_status.split(",") if s.strip()
    )
    return ConfiguracaoDeProjetosDoEspaco(
        espaco_id=orm.espaco_id,
        criado_em=_garantir_utc(orm.criado_em),
        atualizado_em=_garantir_utc(orm.atualizado_em),
        padroes=PadroesNovosProjetos(
            tipo=TipoProjeto(orm.padrao_tipo),
            ciclo_vida=CicloVidaProjeto(orm.padrao_ciclo_vida),
            metodologia=MetodologiaProjeto(orm.padrao_metodologia),
            prioridade=PrioridadeProjeto(orm.padrao_prioridade),
        ),
        recursos_padrao=RecursosModularesPadrao(
            tarefas=orm.recurso_tarefas,
            epicos=orm.recurso_epicos,
            roadmap=orm.recurso_roadmap,
            controle_horas=orm.recurso_controle_horas,
            documentacao=orm.recurso_documentacao,
            controle_financeiro=orm.recurso_controle_financeiro,
            git_deploys=orm.recurso_git_deploys,
            agentes_skills=orm.recurso_agentes_skills,
            workflows_automacoes=orm.recurso_workflows_automacoes,
        ),
        politica_carga_horaria=PoliticaCargaHoraria(orm.politica_carga_horaria),
        alertas=PoliticaAlertasPrazo(
            ativo=orm.alertas_ativo,
            dias_antecedencia=orm.alertas_dias_antecedencia,
            alerta_prazo_proximo=orm.alertas_prazo_proximo,
            alerta_prazo_vencido=orm.alertas_prazo_vencido,
        ),
        visibilidade=PoliticaVisibilidadeListagem(
            status_padrao=status_padrao,
        ),
        arquivamento=PoliticaArquivamento(
            ativo=orm.arquivamento_ativo,
            dias_apos_conclusao=orm.arquivamento_dias_conclusao,
            dias_apos_cancelamento=orm.arquivamento_dias_cancelamento,
            dias_inatividade=orm.arquivamento_dias_inatividade,
        ),
    )


def _configuracao_espaco_para_orm(
    cfg: ConfiguracaoDeProjetosDoEspaco,
) -> EspacoProjetosConfiguracaoORM:
    p = cfg.padroes
    r = cfg.recursos_padrao
    a = cfg.alertas
    v = cfg.visibilidade
    arq = cfg.arquivamento

    status_str = ",".join(sorted(s.value for s in v.status_padrao))

    return EspacoProjetosConfiguracaoORM(
        espaco_id=cfg.espaco_id,
        padrao_tipo=p.tipo.value,
        padrao_ciclo_vida=p.ciclo_vida.value,
        padrao_metodologia=p.metodologia.value,
        padrao_prioridade=p.prioridade.value,
        recurso_tarefas=r.tarefas,
        recurso_epicos=r.epicos,
        recurso_roadmap=r.roadmap,
        recurso_controle_horas=r.controle_horas,
        recurso_documentacao=r.documentacao,
        recurso_controle_financeiro=r.controle_financeiro,
        recurso_git_deploys=r.git_deploys,
        recurso_agentes_skills=r.agentes_skills,
        recurso_workflows_automacoes=r.workflows_automacoes,
        politica_carga_horaria=cfg.politica_carga_horaria.value,
        alertas_ativo=a.ativo,
        alertas_dias_antecedencia=a.dias_antecedencia,
        alertas_prazo_proximo=a.alerta_prazo_proximo,
        alertas_prazo_vencido=a.alerta_prazo_vencido,
        visibilidade_status=status_str,
        arquivamento_ativo=arq.ativo,
        arquivamento_dias_conclusao=arq.dias_apos_conclusao,
        arquivamento_dias_cancelamento=arq.dias_apos_cancelamento,
        arquivamento_dias_inatividade=arq.dias_inatividade,
        criado_em=cfg.criado_em,
        atualizado_em=cfg.atualizado_em,
    )


class RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy:
    """Implementacao SQLAlchemy do repositorio de configuracoes de projetos do espaco."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def obter_ou_criar_padrao(
        self,
        espaco_id: UUID,
    ) -> ConfiguracaoDeProjetosDoEspaco:
        """Obtem configuracao existente ou cria padrao 1:1 de forma idempotente."""
        async with self._session_factory() as session:
            stmt = select(EspacoProjetosConfiguracaoORM).where(
                EspacoProjetosConfiguracaoORM.espaco_id == espaco_id
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            if orm is not None:
                return _configuracao_espaco_para_dominio(orm)

        padrao = ConfiguracaoDeProjetosDoEspaco.criar_padrao(espaco_id=espaco_id)
        orm_novo = _configuracao_espaco_para_orm(padrao)

        try:
            async with self._session_factory() as session, session.begin():
                session.add(orm_novo)
            return padrao
        except IntegrityError:
            # Em caso de corrida concorrente, busca o registro persistido
            async with self._session_factory() as session:
                stmt = select(EspacoProjetosConfiguracaoORM).where(
                    EspacoProjetosConfiguracaoORM.espaco_id == espaco_id
                )
                orm = (await session.execute(stmt)).scalar_one()
                return _configuracao_espaco_para_dominio(orm)

    async def salvar(
        self,
        configuracao: ConfiguracaoDeProjetosDoEspaco,
    ) -> ConfiguracaoDeProjetosDoEspaco:
        """Persiste ou atualiza a configuracao do espaco."""
        orm = _configuracao_espaco_para_orm(configuracao)
        async with self._session_factory() as session, session.begin():
            stmt = select(EspacoProjetosConfiguracaoORM).where(
                EspacoProjetosConfiguracaoORM.espaco_id == configuracao.espaco_id
            )
            existente = (await session.execute(stmt)).scalar_one_or_none()
            if existente is None:
                session.add(orm)
            else:
                existente.padrao_tipo = orm.padrao_tipo
                existente.padrao_ciclo_vida = orm.padrao_ciclo_vida
                existente.padrao_metodologia = orm.padrao_metodologia
                existente.padrao_prioridade = orm.padrao_prioridade
                existente.recurso_tarefas = orm.recurso_tarefas
                existente.recurso_epicos = orm.recurso_epicos
                existente.recurso_roadmap = orm.recurso_roadmap
                existente.recurso_controle_horas = orm.recurso_controle_horas
                existente.recurso_documentacao = orm.recurso_documentacao
                existente.recurso_controle_financeiro = orm.recurso_controle_financeiro
                existente.recurso_git_deploys = orm.recurso_git_deploys
                existente.recurso_agentes_skills = orm.recurso_agentes_skills
                existente.recurso_workflows_automacoes = orm.recurso_workflows_automacoes
                existente.politica_carga_horaria = orm.politica_carga_horaria
                existente.alertas_ativo = orm.alertas_ativo
                existente.alertas_dias_antecedencia = orm.alertas_dias_antecedencia
                existente.alertas_prazo_proximo = orm.alertas_prazo_proximo
                existente.alertas_prazo_vencido = orm.alertas_prazo_vencido
                existente.visibilidade_status = orm.visibilidade_status
                existente.arquivamento_ativo = orm.arquivamento_ativo
                existente.arquivamento_dias_conclusao = orm.arquivamento_dias_conclusao
                existente.arquivamento_dias_cancelamento = orm.arquivamento_dias_cancelamento
                existente.arquivamento_dias_inatividade = orm.arquivamento_dias_inatividade
                existente.atualizado_em = orm.atualizado_em
        return configuracao

    async def calcular_horas_alocadas_projetos_ativos(
        self,
        espaco_id: UUID,
    ) -> tuple[Decimal, int]:
        """Calcula soma de horas semanais e total de projetos continuos ativos sem meta."""
        async with self._session_factory() as session:
            stmt = select(
                func.coalesce(func.sum(ProjetoORM.meta_semanal_horas), Decimal("0.0")),
                func.count(case((ProjetoORM.meta_semanal_horas.is_(None), 1))),
            ).where(
                ProjetoORM.espaco_id == espaco_id,
                ProjetoORM.ciclo_vida == CicloVidaProjeto.EVOLUCAO_CONTINUA.value,
                ProjetoORM.status.in_([s.value for s in STATUS_PROJETO_ATIVOS]),
            )
            linha = (await session.execute(stmt)).one()
            soma_horas = Decimal(str(linha[0]))
            qtd_sem_meta = int(linha[1])
            return soma_horas, qtd_sem_meta


def _tarefa_para_dominio(orm: TarefaORM) -> Tarefa:
    """Converte TarefaORM para entidade Tarefa de dominio."""
    return Tarefa(
        id=orm.id,
        espaco_id=orm.espaco_id,
        projeto_id=orm.projeto_id,
        criado_por_usuario_id=orm.criado_por_usuario_id,
        titulo=orm.titulo,
        descricao=orm.descricao,
        status=StatusTarefa(orm.status),
        prioridade=PrioridadeTarefa(orm.prioridade),
        data_inicio=orm.data_inicio,
        prazo_final=orm.prazo_final,
        estimativa_horas=orm.estimativa_horas,
        concluido_em=orm.concluido_em,
        chave_idempotencia=orm.chave_idempotencia,
        hash_idempotencia=orm.hash_idempotencia,
        criado_em=orm.criado_em,
        atualizado_em=orm.atualizado_em,
        nome_projeto=orm.projeto.nome if orm.projeto is not None else None,
        epico_id=orm.epico_id,
        nome_epico=orm.epico.titulo if orm.epico is not None else None,
    )


def _tarefa_para_orm(tarefa: Tarefa) -> TarefaORM:
    """Converte entidade Tarefa de dominio para TarefaORM."""
    return TarefaORM(
        id=tarefa.id,
        espaco_id=tarefa.espaco_id,
        projeto_id=tarefa.projeto_id,
        criado_por_usuario_id=tarefa.criado_por_usuario_id,
        epico_id=tarefa.epico_id,
        chave_idempotencia=tarefa.chave_idempotencia,
        hash_idempotencia=tarefa.hash_idempotencia,
        titulo=tarefa.titulo,
        descricao=tarefa.descricao,
        status=tarefa.status.value,
        prioridade=tarefa.prioridade.value,
        data_inicio=tarefa.data_inicio,
        prazo_final=tarefa.prazo_final,
        estimativa_horas=tarefa.estimativa_horas,
        concluido_em=tarefa.concluido_em,
        criado_em=tarefa.criado_em,
        atualizado_em=tarefa.atualizado_em,
    )


class LeitorDeProjetosSQLAlchemy(LeitorDeProjetosParaTarefas):
    """Implementa LeitorDeProjetosParaTarefas via SQLAlchemy."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def obter_projeto_para_tarefas(
        self,
        espaco_id: UUID,
        projeto_id: UUID,
    ) -> ProjetoResumoTarefas | None:
        async with self._session_factory() as session:
            stmt = (
                select(ProjetoORM)
                .options(selectinload(ProjetoORM.configuracao))
                .where(
                    ProjetoORM.id == projeto_id,
                    ProjetoORM.espaco_id == espaco_id,
                )
            )
            p = (await session.execute(stmt)).scalar_one_or_none()
            if p is None:
                return None
            recurso_tarefas = True
            if p.configuracao is not None:
                recurso_tarefas = p.configuracao.tarefas
            return ProjetoResumoTarefas(
                id=p.id,
                espaco_id=p.espaco_id,
                nome=p.nome,
                status=p.status,
                recurso_tarefas_habilitado=recurso_tarefas,
            )

    async def listar_projetos_elegiveis(
        self,
        espaco_id: UUID,
    ) -> list[ProjetoResumoTarefas]:
        async with self._session_factory() as session:
            stmt = (
                select(ProjetoORM)
                .options(selectinload(ProjetoORM.configuracao))
                .where(
                    ProjetoORM.espaco_id == espaco_id,
                    ProjetoORM.status.in_(("planejamento", "em_andamento", "pausado")),
                )
                .order_by(ProjetoORM.nome.asc())
            )
            projetos = (await session.execute(stmt)).scalars().all()
            elegiveis: list[ProjetoResumoTarefas] = []
            for p in projetos:
                recurso_tarefas = True
                if p.configuracao is not None:
                    recurso_tarefas = p.configuracao.tarefas
                if recurso_tarefas:
                    elegiveis.append(
                        ProjetoResumoTarefas(
                            id=p.id,
                            espaco_id=p.espaco_id,
                            nome=p.nome,
                            status=p.status,
                            recurso_tarefas_habilitado=True,
                        )
                    )
            return elegiveis


class RepositorioDeTarefasSQLAlchemy(RepositorioDeTarefas):
    """Implementa RepositorioDeTarefas via SQLAlchemy com prevencao N+1 e agregacao."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def salvar(self, tarefa: Tarefa) -> None:
        orm = _tarefa_para_orm(tarefa)
        async with self._session_factory() as session, session.begin():
            stmt = select(TarefaORM).where(TarefaORM.id == tarefa.id)
            existente = (await session.execute(stmt)).scalar_one_or_none()
            if existente is None:
                session.add(orm)
            else:
                existente.projeto_id = orm.projeto_id
                existente.titulo = orm.titulo
                existente.descricao = orm.descricao
                existente.epico_id = orm.epico_id
                existente.status = orm.status
                existente.prioridade = orm.prioridade
                existente.data_inicio = orm.data_inicio
                existente.prazo_final = orm.prazo_final
                existente.estimativa_horas = orm.estimativa_horas
                existente.concluido_em = orm.concluido_em
                existente.atualizado_em = orm.atualizado_em

    async def obter_por_id(self, espaco_id: UUID, tarefa_id: UUID) -> Tarefa | None:
        async with self._session_factory() as session:
            stmt = (
                select(TarefaORM)
                .options(selectinload(TarefaORM.projeto), selectinload(TarefaORM.epico))
                .where(
                    TarefaORM.id == tarefa_id,
                    TarefaORM.espaco_id == espaco_id,
                )
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            if orm is None:
                return None
            return _tarefa_para_dominio(orm)

    async def obter_por_idempotencia(
        self,
        espaco_id: UUID,
        chave_idempotencia: str,
    ) -> Tarefa | None:
        async with self._session_factory() as session:
            stmt = (
                select(TarefaORM)
                .options(selectinload(TarefaORM.projeto))
                .where(
                    TarefaORM.espaco_id == espaco_id,
                    TarefaORM.chave_idempotencia == chave_idempotencia,
                )
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            if orm is None:
                return None
            return _tarefa_para_dominio(orm)

    async def listar(
        self,
        espaco_id: UUID,
        criterios: CriteriosListagemTarefas,
    ) -> tuple[list[Tarefa], int]:
        async with self._session_factory() as session:
            condicoes = [TarefaORM.espaco_id == espaco_id]
            if criterios.projeto_id is not None:
                condicoes.append(TarefaORM.projeto_id == criterios.projeto_id)
            if criterios.epico_id is not None:
                condicoes.append(TarefaORM.epico_id == criterios.epico_id)
            if criterios.apenas_com_prazo:
                condicoes.append(TarefaORM.prazo_final.is_not(None))
            if criterios.status is not None:
                condicoes.append(TarefaORM.status == criterios.status.value)
            if criterios.prioridade is not None:
                condicoes.append(TarefaORM.prioridade == criterios.prioridade.value)
            if criterios.busca:
                termo = f"%{criterios.busca.strip()}%"
                condicoes.append(
                    sa.or_(
                        TarefaORM.titulo.ilike(termo),
                        TarefaORM.descricao.ilike(termo),
                    )
                )

            count_stmt = select(func.count(TarefaORM.id)).where(*condicoes)
            total = int((await session.execute(count_stmt)).scalar_one())

            col_map = {
                CampoOrdenacaoTarefa.CRIADO_EM: TarefaORM.criado_em,
                CampoOrdenacaoTarefa.PRAZO_FINAL: TarefaORM.prazo_final,
                CampoOrdenacaoTarefa.PRIORIDADE: TarefaORM.prioridade,
                CampoOrdenacaoTarefa.TITULO: TarefaORM.titulo,
            }
            col_ordem = col_map[criterios.ordenar_por]
            order_expr = (
                col_ordem.desc().nulls_last()
                if criterios.ordem is DirecaoOrdenacaoTarefa.DESC
                else col_ordem.asc().nulls_last()
            )

            stmt = (
                select(TarefaORM)
                .options(selectinload(TarefaORM.projeto), selectinload(TarefaORM.epico))
                .where(*condicoes)
                .order_by(order_expr, TarefaORM.id.asc())
                .offset((criterios.pagina - 1) * criterios.tamanho_pagina)
                .limit(criterios.tamanho_pagina)
            )
            orms = (await session.execute(stmt)).scalars().all()
            return [_tarefa_para_dominio(orm) for orm in orms], total

    async def obter_indicadores(
        self,
        espaco_id: UUID,
        projeto_id: UUID | None = None,
        data_referencia: date | None = None,
    ) -> IndicadoresTarefas:
        async with self._session_factory() as session:
            condicoes = [TarefaORM.espaco_id == espaco_id]
            if projeto_id is not None:
                condicoes.append(TarefaORM.projeto_id == projeto_id)

            data_ref = data_referencia or hoje_oficial()

            stmt = select(
                func.count(TarefaORM.id),
                func.coalesce(func.sum(case((TarefaORM.status == "pendente", 1), else_=0)), 0),
                func.coalesce(func.sum(case((TarefaORM.status == "em_andamento", 1), else_=0)), 0),
                func.coalesce(func.sum(case((TarefaORM.status == "bloqueada", 1), else_=0)), 0),
                func.coalesce(func.sum(case((TarefaORM.status == "concluida", 1), else_=0)), 0),
                func.coalesce(func.sum(case((TarefaORM.status == "cancelada", 1), else_=0)), 0),
                func.coalesce(
                    func.sum(
                        case(
                            (
                                sa.and_(
                                    TarefaORM.status.in_(("pendente", "em_andamento", "bloqueada")),
                                    TarefaORM.prazo_final.is_not(None),
                                    TarefaORM.prazo_final < data_ref,
                                ),
                                1,
                            ),
                            else_=0,
                        )
                    ),
                    0,
                ),
            ).where(*condicoes)
            linha = (await session.execute(stmt)).one()
            return IndicadoresTarefas.calcular(
                total=int(linha[0]),
                pendentes=int(linha[1]),
                em_andamento=int(linha[2]),
                bloqueadas=int(linha[3]),
                concluidas=int(linha[4]),
                canceladas=int(linha[5]),
                atrasadas=int(linha[6]),
            )

    async def excluir(self, espaco_id: UUID, tarefa_id: UUID) -> None:
        async with self._session_factory() as session, session.begin():
            stmt = select(TarefaORM.id).where(
                TarefaORM.id == tarefa_id,
                TarefaORM.espaco_id == espaco_id,
            )
            achado = (await session.execute(stmt)).scalar_one_or_none()
            if achado is not None:
                del_stmt = delete(TarefaORM).where(TarefaORM.id == tarefa_id)
                await session.execute(del_stmt)


def _epico_para_dominio(
    orm: EpicoORM,
    total_tarefas: int = 0,
    tarefas_concluidas: int = 0,
) -> Epico:
    return Epico(
        id=orm.id,
        projeto_id=orm.projeto_id,
        titulo=orm.titulo,
        descricao=orm.descricao,
        status=StatusEpico(orm.status),
        data_inicio=orm.data_inicio,
        data_alvo=orm.data_alvo,
        criado_em=_garantir_utc(orm.criado_em),
        atualizado_em=_garantir_utc(orm.atualizado_em),
        nome_projeto=orm.projeto.nome if orm.projeto is not None else None,
        total_tarefas=total_tarefas,
        tarefas_concluidas=tarefas_concluidas,
    )


def _reuniao_para_dominio(orm: ReuniaoORM) -> Reuniao:
    return Reuniao(
        id=orm.id,
        espaco_id=orm.espaco_id,
        projeto_id=orm.projeto_id,
        criado_por_usuario_id=orm.criado_por_usuario_id,
        titulo=orm.titulo,
        data_inicio=_garantir_utc(orm.data_inicio),
        data_fim=_garantir_utc(orm.data_fim),
        link_url=orm.link_url,
        pauta=orm.pauta,
        status=StatusReuniao(orm.status),
        criado_em=_garantir_utc(orm.criado_em),
        atualizado_em=_garantir_utc(orm.atualizado_em),
        nome_projeto=orm.projeto.nome if orm.projeto is not None else None,
    )


class RepositorioDeEpicosSQLAlchemy(RepositorioDeEpicos):
    """Implementa RepositorioDeEpicos via SQLAlchemy com cálculo de progresso ponderado."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def salvar(self, epico: Epico) -> None:
        async with self._session_factory() as session, session.begin():
            existente = (
                await session.execute(select(EpicoORM).where(EpicoORM.id == epico.id))
            ).scalar_one_or_none()
            if existente is None:
                orm = EpicoORM(
                    id=epico.id,
                    projeto_id=epico.projeto_id,
                    titulo=epico.titulo,
                    descricao=epico.descricao,
                    status=epico.status.value,
                    data_inicio=epico.data_inicio,
                    data_alvo=epico.data_alvo,
                    criado_em=epico.criado_em,
                    atualizado_em=epico.atualizado_em,
                )
                session.add(orm)
            else:
                existente.titulo = epico.titulo
                existente.descricao = epico.descricao
                existente.status = epico.status.value
                existente.data_inicio = epico.data_inicio
                existente.data_alvo = epico.data_alvo
                existente.atualizado_em = epico.atualizado_em

    async def obter_por_id(self, epico_id: UUID) -> Epico | None:
        async with self._session_factory() as session:
            stmt = (
                select(
                    EpicoORM,
                    func.coalesce(
                        func.sum(case((TarefaORM.status != "cancelada", 1), else_=0)),
                        0,
                    ).label("total_tarefas"),
                    func.coalesce(
                        func.sum(case((TarefaORM.status == "concluida", 1), else_=0)),
                        0,
                    ).label("tarefas_concluidas"),
                )
                .join(ProjetoORM, EpicoORM.projeto_id == ProjetoORM.id)
                .outerjoin(TarefaORM, TarefaORM.epico_id == EpicoORM.id)
                .options(selectinload(EpicoORM.projeto))
                .where(EpicoORM.id == epico_id)
                .group_by(EpicoORM.id, ProjetoORM.id)
            )
            linha = (await session.execute(stmt)).first()
            if linha is None:
                return None
            orm, total_tarefas, concluidas = linha
            return _epico_para_dominio(orm, int(total_tarefas), int(concluidas))

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        *,
        projeto_id: UUID | None = None,
        status: StatusEpico | None = None,
    ) -> list[Epico]:
        async with self._session_factory() as session:
            condicoes = [ProjetoORM.espaco_id == espaco_id]
            if projeto_id is not None:
                condicoes.append(EpicoORM.projeto_id == projeto_id)
            if status is not None:
                condicoes.append(EpicoORM.status == status.value)

            stmt = (
                select(
                    EpicoORM,
                    func.coalesce(
                        func.sum(case((TarefaORM.status != "cancelada", 1), else_=0)),
                        0,
                    ).label("total_tarefas"),
                    func.coalesce(
                        func.sum(case((TarefaORM.status == "concluida", 1), else_=0)),
                        0,
                    ).label("tarefas_concluidas"),
                )
                .join(ProjetoORM, EpicoORM.projeto_id == ProjetoORM.id)
                .outerjoin(TarefaORM, TarefaORM.epico_id == EpicoORM.id)
                .options(selectinload(EpicoORM.projeto))
                .where(*condicoes)
                .group_by(EpicoORM.id, ProjetoORM.id)
                .order_by(EpicoORM.criado_em.desc())
            )
            linhas = (await session.execute(stmt)).all()
            return [
                _epico_para_dominio(orm, int(total), int(concluidas))
                for orm, total, concluidas in linhas
            ]

    async def listar_por_projeto(self, projeto_id: UUID) -> list[Epico]:
        async with self._session_factory() as session:
            stmt = (
                select(
                    EpicoORM,
                    func.coalesce(
                        func.sum(case((TarefaORM.status != "cancelada", 1), else_=0)),
                        0,
                    ).label("total_tarefas"),
                    func.coalesce(
                        func.sum(case((TarefaORM.status == "concluida", 1), else_=0)),
                        0,
                    ).label("tarefas_concluidas"),
                )
                .join(ProjetoORM, EpicoORM.projeto_id == ProjetoORM.id)
                .outerjoin(TarefaORM, TarefaORM.epico_id == EpicoORM.id)
                .options(selectinload(EpicoORM.projeto))
                .where(EpicoORM.projeto_id == projeto_id)
                .group_by(EpicoORM.id, ProjetoORM.id)
                .order_by(EpicoORM.criado_em.desc())
            )
            linhas = (await session.execute(stmt)).all()
            return [
                _epico_para_dominio(orm, int(total), int(concluidas))
                for orm, total, concluidas in linhas
            ]

    async def excluir(self, epico_id: UUID) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(
                update(TarefaORM).where(TarefaORM.epico_id == epico_id).values(epico_id=None)
            )
            await session.execute(delete(EpicoORM).where(EpicoORM.id == epico_id))


class RepositorioDeReunioesSQLAlchemy(RepositorioDeReunioes):
    """Implementa RepositorioDeReunioes via SQLAlchemy."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def salvar(self, reuniao: Reuniao) -> None:
        async with self._session_factory() as session, session.begin():
            existente = (
                await session.execute(select(ReuniaoORM).where(ReuniaoORM.id == reuniao.id))
            ).scalar_one_or_none()
            if existente is None:
                orm = ReuniaoORM(
                    id=reuniao.id,
                    espaco_id=reuniao.espaco_id,
                    projeto_id=reuniao.projeto_id,
                    criado_por_usuario_id=reuniao.criado_por_usuario_id,
                    titulo=reuniao.titulo,
                    data_inicio=reuniao.data_inicio,
                    data_fim=reuniao.data_fim,
                    link_url=reuniao.link_url,
                    pauta=reuniao.pauta,
                    status=reuniao.status.value,
                    criado_em=reuniao.criado_em,
                    atualizado_em=reuniao.atualizado_em,
                )
                session.add(orm)
            else:
                existente.titulo = reuniao.titulo
                existente.projeto_id = reuniao.projeto_id
                existente.data_inicio = reuniao.data_inicio
                existente.data_fim = reuniao.data_fim
                existente.link_url = reuniao.link_url
                existente.pauta = reuniao.pauta
                existente.status = reuniao.status.value
                existente.atualizado_em = reuniao.atualizado_em

    async def obter_por_id(self, reuniao_id: UUID) -> Reuniao | None:
        async with self._session_factory() as session:
            stmt = (
                select(ReuniaoORM)
                .options(selectinload(ReuniaoORM.projeto))
                .where(ReuniaoORM.id == reuniao_id)
            )
            orm = (await session.execute(stmt)).scalar_one_or_none()
            if orm is None:
                return None
            return _reuniao_para_dominio(orm)

    async def listar_por_espaco(
        self,
        espaco_id: UUID,
        *,
        status: StatusReuniao | None = None,
        projeto_id: UUID | None = None,
    ) -> list[Reuniao]:
        async with self._session_factory() as session:
            condicoes = [ReuniaoORM.espaco_id == espaco_id]
            if status is not None:
                condicoes.append(ReuniaoORM.status == status.value)
            if projeto_id is not None:
                condicoes.append(ReuniaoORM.projeto_id == projeto_id)

            stmt = (
                select(ReuniaoORM)
                .options(selectinload(ReuniaoORM.projeto))
                .where(*condicoes)
                .order_by(ReuniaoORM.data_inicio.asc())
            )
            orms = (await session.execute(stmt)).scalars().all()
            return [_reuniao_para_dominio(orm) for orm in orms]

    async def excluir(self, reuniao_id: UUID) -> None:
        async with self._session_factory() as session, session.begin():
            await session.execute(delete(ReuniaoORM).where(ReuniaoORM.id == reuniao_id))
