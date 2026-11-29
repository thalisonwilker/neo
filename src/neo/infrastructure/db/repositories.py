"""Implementacoes SQLAlchemy das portas de persistencia de Identidade."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, cast
from uuid import UUID

from sqlalchemy import CursorResult, case, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from neo.domain.identidade import (
    Email,
    EmailAutorizado,
    Espaco,
    IdentidadeExterna,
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
from neo.infrastructure.db.models import (
    EmailAutorizadoORM,
    EspacoORM,
    EspacoProjetosConfiguracaoORM,
    ProjetoConfiguracaoORM,
    ProjetoORM,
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
        identidade=IdentidadeExterna(orm.clerk_user_id),
        email=Email(orm.email),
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

    async def buscar_por_identidade(self, identidade: IdentidadeExterna) -> Usuario | None:
        """Busca Usuario pela identidade externa carregando Espacos e contagem real de projetos."""
        async with self._session_factory() as session:
            stmt = (
                select(UsuarioORM)
                .options(selectinload(UsuarioORM.espacos))
                .where(UsuarioORM.clerk_user_id == identidade.clerk_user_id)
            )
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
            clerk_user_id=usuario.identidade.clerk_user_id,
            email=usuario.email.valor,
            nome_exibicao=usuario.nome_exibicao.valor if usuario.nome_exibicao else None,
            primeiro_acesso_em=usuario.primeiro_acesso_em,
            criado_em=usuario.criado_em,
        )
        try:
            async with self._session_factory() as session, session.begin():
                session.add(orm)
            return usuario, True
        except IntegrityError:
            existente = await self.buscar_por_identidade(usuario.identidade)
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

        atualizado = await self.buscar_por_identidade(usuario.identidade)
        if atualizado is None:
            raise RuntimeError("Usuario nao encontrado apos gravacao do primeiro acesso.")
        return atualizado

    async def adicionar_espaco(self, espaco: Espaco) -> None:
        """Grava um novo Espaco do Usuario numa transacao (0040)."""
        async with self._session_factory() as session, session.begin():
            session.add(_espaco_para_orm(espaco))


class RepositorioDeListaDePermissaoSQLAlchemy:
    """Repositorio da Lista de permissao persistido em `emails_autorizados`."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def esta_autorizado(self, email: Email) -> bool:
        """Retorna True se o e-mail normalizado consta na Lista de permissao."""
        async with self._session_factory() as session:
            stmt = select(EmailAutorizadoORM.email).where(EmailAutorizadoORM.email == email.valor)
            return (await session.execute(stmt)).scalar_one_or_none() is not None

    async def adicionar(self, email: Email) -> tuple[EmailAutorizado, bool]:
        """Adiciona um e-mail na lista de forma idempotente."""
        agora = datetime.now(UTC)
        orm = EmailAutorizadoORM(email=email.valor, criado_em=agora)
        try:
            async with self._session_factory() as session, session.begin():
                session.add(orm)
            return EmailAutorizado(email=email, criado_em=agora), True
        except IntegrityError:
            async with self._session_factory() as session:
                stmt = select(EmailAutorizadoORM).where(EmailAutorizadoORM.email == email.valor)
                existente = (await session.execute(stmt)).scalar_one()
                return (
                    EmailAutorizado(
                        email=Email(existente.email),
                        criado_em=_garantir_utc(existente.criado_em),
                    ),
                    False,
                )

    async def listar(self) -> list[EmailAutorizado]:
        """Lista todos os e-mails autorizados em ordem alfabetica."""
        async with self._session_factory() as session:
            stmt = select(EmailAutorizadoORM).order_by(EmailAutorizadoORM.email)
            linhas = (await session.execute(stmt)).scalars().all()
            return [
                EmailAutorizado(
                    email=Email(item.email),
                    criado_em=_garantir_utc(item.criado_em),
                )
                for item in linhas
            ]

    async def remover(self, email: Email) -> bool:
        """Remove o e-mail informado; retorna False se nao existir."""
        async with self._session_factory() as session, session.begin():
            stmt = delete(EmailAutorizadoORM).where(EmailAutorizadoORM.email == email.valor)
            resultado = cast(CursorResult[Any], await session.execute(stmt))
            return (resultado.rowcount or 0) > 0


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
