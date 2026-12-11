"""Modelos ORM SQLAlchemy do bounded context Identidade."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    false,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from neo.infrastructure.db.base import Base


class UsuarioORM(Base):
    """Tabela `usuarios` mapeando o agregado Usuario."""

    __tablename__ = "usuarios"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    email_confirmado_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    nome_exibicao: Mapped[str | None] = mapped_column(String(60), nullable=True)
    primeiro_acesso_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    espacos: Mapped[list[EspacoORM]] = relationship(
        back_populates="usuario",
        cascade="all, delete-orphan",
        order_by="EspacoORM.criado_em",
    )


class EspacoORM(Base):
    """Tabela `espacos` mapeando os Espacos pertencentes a um Usuario."""

    __tablename__ = "espacos"
    __table_args__ = (
        CheckConstraint("meta_semanal BETWEEN 1 AND 168", name="ck_espacos_meta_semanal_faixa"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    meta_semanal: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    agentes_sugeridos: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )

    usuario: Mapped[UsuarioORM] = relationship(back_populates="espacos")


class SessaoORM(Base):
    """Tabela `sessoes`: so o hash do token e guardado."""

    __tablename__ = "sessoes"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TokenDeContaORM(Base):
    """Tabela `tokens_de_conta`: links de uso unico enviados por e-mail."""

    __tablename__ = "tokens_de_conta"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuario_id: Mapped[UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    finalidade: Mapped[str] = mapped_column(String(20), nullable=False)
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TentativaORM(Base):
    """Tabela `tentativas`: contador do limite de entradas e de envios."""

    __tablename__ = "tentativas"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    chave: Mapped[str] = mapped_column(String(270), index=True, nullable=False)
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ProjetoORM(Base):
    """Tabela `projetos` pertencente ao bounded context Projetos (0044)."""

    __tablename__ = "projetos"
    __table_args__ = (
        UniqueConstraint(
            "espaco_id",
            "chave_idempotencia",
            name="uq_projetos_espaco_chave_idempotencia",
        ),
        CheckConstraint(
            "tipo IN ('desenvolvimento_software', 'comercial', 'operacional', "
            "'pesquisa', 'marketing', 'personalizado')",
            name="ck_projetos_tipo",
        ),
        CheckConstraint(
            "ciclo_vida IN ('prazo_definido', 'evolucao_continua')",
            name="ck_projetos_ciclo_vida",
        ),
        CheckConstraint(
            "status IN ('planejamento', 'em_andamento', 'pausado', "
            "'concluido', 'cancelado', 'arquivado')",
            name="ck_projetos_status",
        ),
        CheckConstraint(
            "prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_projetos_prioridade",
        ),
        CheckConstraint(
            "metodologia IN ('kanban', 'scrum', 'lista_tarefas', 'personalizada')",
            name="ck_projetos_metodologia",
        ),
        CheckConstraint(
            "prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio",
            name="ck_projetos_prazo_apos_inicio",
        ),
        CheckConstraint(
            "estimativa_horas IS NULL OR estimativa_horas >= 0",
            name="ck_projetos_estimativa_nao_negativa",
        ),
        CheckConstraint(
            "meta_semanal_horas IS NULL OR (meta_semanal_horas >= 0 AND meta_semanal_horas <= 168)",
            name="ck_projetos_meta_semanal_faixa",
        ),
        CheckConstraint(
            "(ciclo_vida = 'prazo_definido' AND meta_semanal_horas IS NULL) "
            "OR (ciclo_vida = 'evolucao_continua' AND prazo_final IS NULL)",
            name="ck_projetos_ciclo_vida_campos",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    espaco_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("espacos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    criado_por_usuario_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chave_idempotencia: Mapped[str | None] = mapped_column(String(128), nullable=True)
    hash_idempotencia: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    objetivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    ciclo_vida: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    prioridade: Mapped[str] = mapped_column(String(20), nullable=False)
    metodologia: Mapped[str] = mapped_column(String(30), nullable=False)
    data_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    prazo_final: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_encerramento: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    estimativa_horas: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    meta_semanal_horas: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    configuracao: Mapped[ProjetoConfiguracaoORM] = relationship(
        back_populates="projeto",
        uselist=False,
        cascade="all, delete-orphan",
    )
    tarefas: Mapped[list[TarefaORM]] = relationship(
        back_populates="projeto",
        cascade="all, delete-orphan",
        order_by="TarefaORM.criado_em.desc()",
    )
    epicos: Mapped[list[EpicoORM]] = relationship(
        back_populates="projeto",
        cascade="all, delete-orphan",
        order_by="EpicoORM.criado_em.desc()",
    )


class ProjetoConfiguracaoORM(Base):
    """Tabela 1:1 `projeto_configuracoes` com as preferencias modulares do Projeto (0044)."""

    __tablename__ = "projeto_configuracoes"

    projeto_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tarefas: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    epicos: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    roadmap: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    controle_horas: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    documentacao: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    controle_financeiro: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    git_deploys: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    agentes_skills: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    workflows_automacoes: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    projeto: Mapped[ProjetoORM] = relationship(back_populates="configuracao")


class EspacoProjetosConfiguracaoORM(Base):
    """Tabela 1:1 `espaco_projetos_configuracoes` com configuracoes do modulo Projetos (0046)."""

    __tablename__ = "espaco_projetos_configuracoes"
    __table_args__ = (
        CheckConstraint(
            "politica_carga_horaria IN ('livre', 'alerta', 'restritiva')",
            name="ck_espaco_proj_cfg_politica",
        ),
        CheckConstraint(
            "alertas_dias_antecedencia >= 1 AND alertas_dias_antecedencia <= 365",
            name="ck_espaco_proj_cfg_dias_alerta",
        ),
        CheckConstraint(
            "padrao_tipo IN ('desenvolvimento_software', 'comercial', 'operacional', "
            "'pesquisa', 'marketing', 'personalizado')",
            name="ck_espaco_proj_cfg_padrao_tipo",
        ),
        CheckConstraint(
            "padrao_ciclo_vida IN ('prazo_definido', 'evolucao_continua')",
            name="ck_espaco_proj_cfg_padrao_ciclo",
        ),
        CheckConstraint(
            "padrao_metodologia IN ('kanban', 'scrum', 'lista_tarefas', 'personalizada')",
            name="ck_espaco_proj_cfg_padrao_metodo",
        ),
        CheckConstraint(
            "padrao_prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_espaco_proj_cfg_padrao_prio",
        ),
    )

    espaco_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("espacos.id", ondelete="CASCADE"),
        primary_key=True,
    )
    padrao_tipo: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        server_default="desenvolvimento_software",
        default="desenvolvimento_software",
    )
    padrao_ciclo_vida: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default="evolucao_continua",
        default="evolucao_continua",
    )
    padrao_metodologia: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default="kanban",
        default="kanban",
    )
    padrao_prioridade: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="normal",
        default="normal",
    )
    recurso_tarefas: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    recurso_epicos: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    recurso_roadmap: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    recurso_controle_horas: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    recurso_documentacao: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    recurso_controle_financeiro: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    recurso_git_deploys: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    recurso_agentes_skills: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    recurso_workflows_automacoes: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    politica_carga_horaria: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="alerta",
        default="alerta",
    )
    alertas_ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    alertas_dias_antecedencia: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="7", default=7
    )
    alertas_prazo_proximo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    alertas_prazo_vencido: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=true(), default=True
    )
    visibilidade_status: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        server_default="planejamento,em_andamento,pausado",
        default="planejamento,em_andamento,pausado",
    )
    arquivamento_ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false(), default=False
    )
    arquivamento_dias_conclusao: Mapped[int | None] = mapped_column(
        Integer, nullable=True, server_default="30", default=30
    )
    arquivamento_dias_cancelamento: Mapped[int | None] = mapped_column(
        Integer, nullable=True, server_default="30", default=30
    )
    arquivamento_dias_inatividade: Mapped[int | None] = mapped_column(
        Integer, nullable=True, server_default="90", default=90
    )
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EpicoORM(Base):
    """Tabela `epicos` vinculada a Projetos no bounded context Epicos (0048)."""

    __tablename__ = "epicos"
    __table_args__ = (
        Index("ix_epicos_projeto_status", "projeto_id", "status"),
        CheckConstraint(
            "status IN ('planejamento', 'em_andamento', 'concluido', 'cancelado')",
            name="ck_epicos_status",
        ),
        CheckConstraint(
            "data_alvo IS NULL OR data_inicio IS NULL OR data_alvo >= data_inicio",
            name="ck_epicos_alvo_apos_inicio",
        ),
        CheckConstraint(
            "descricao IS NULL OR LENGTH(descricao) <= 5000",
            name="ck_epicos_descricao_limite",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    projeto_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="planejamento",
        default="planejamento",
        index=True,
    )
    data_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_alvo: Mapped[date | None] = mapped_column(Date, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    projeto: Mapped[ProjetoORM] = relationship(back_populates="epicos")
    tarefas: Mapped[list[TarefaORM]] = relationship(back_populates="epico")


class TarefaORM(Base):
    """Tabela `tarefas` pertencente ao bounded context Tarefas (0047)."""

    __tablename__ = "tarefas"
    __table_args__ = (
        UniqueConstraint(
            "espaco_id",
            "chave_idempotencia",
            name="uq_tarefas_espaco_chave_idempotencia",
        ),
        CheckConstraint(
            "status IN ('pendente', 'em_andamento', 'bloqueada', 'concluida', 'cancelada')",
            name="ck_tarefas_status",
        ),
        CheckConstraint(
            "prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_tarefas_prioridade",
        ),
        CheckConstraint(
            "prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio",
            name="ck_tarefas_prazo_apos_inicio",
        ),
        CheckConstraint(
            "estimativa_horas IS NULL OR (estimativa_horas >= 0 AND estimativa_horas <= 9999.99)",
            name="ck_tarefas_estimativa_nao_negativa",
        ),
        CheckConstraint(
            "descricao IS NULL OR LENGTH(descricao) <= 5000",
            name="ck_tarefas_descricao_limite",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    espaco_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("espacos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    projeto_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    criado_por_usuario_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    epico_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("epicos.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    chave_idempotencia: Mapped[str | None] = mapped_column(String(128), nullable=True)
    hash_idempotencia: Mapped[str | None] = mapped_column(String(64), nullable=True)
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="pendente",
        default="pendente",
        index=True,
    )
    prioridade: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="normal",
        default="normal",
    )
    data_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    prazo_final: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    estimativa_horas: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    concluido_em: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    projeto: Mapped[ProjetoORM | None] = relationship(back_populates="tarefas")
    epico: Mapped[EpicoORM | None] = relationship(back_populates="tarefas")
    criado_por_usuario: Mapped[UsuarioORM] = relationship()


class ReuniaoORM(Base):
    """Tabela `reunioes` pertencente ao bounded context Reunioes (0048)."""

    __tablename__ = "reunioes"
    __table_args__ = (
        Index("ix_reunioes_espaco_inicio", "espaco_id", "data_inicio"),
        CheckConstraint(
            "status IN ('agendada', 'realizada', 'cancelada')",
            name="ck_reunioes_status",
        ),
        CheckConstraint(
            "data_fim >= data_inicio",
            name="ck_reunioes_fim_apos_inicio",
        ),
        CheckConstraint(
            "pauta IS NULL OR LENGTH(pauta) <= 5000",
            name="ck_reunioes_pauta_limite",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    espaco_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("espacos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    projeto_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    criado_por_usuario_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(150), nullable=False)
    data_inicio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    data_fim: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    link_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    pauta: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="agendada",
        default="agendada",
        index=True,
    )
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    espaco: Mapped[EspacoORM] = relationship()
    projeto: Mapped[ProjetoORM | None] = relationship()
    criado_por_usuario: Mapped[UsuarioORM] = relationship()


class LancamentoORM(Base):
    """Tabela `lancamentos` do bounded context Orcamentos (0050); valores em centavos de BRL."""

    __tablename__ = "lancamentos"
    __table_args__ = (
        CheckConstraint("tipo IN ('receita', 'despesa')", name="ck_lancamentos_tipo"),
        CheckConstraint(
            "valor_centavos > 0 AND valor_centavos <= 99999999999",
            name="ck_lancamentos_valor_faixa",
        ),
        CheckConstraint("LENGTH(descricao) BETWEEN 1 AND 200", name="ck_lancamentos_descricao"),
        Index("ix_lancamentos_espaco_data", "espaco_id", "data"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    espaco_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("espacos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    projeto_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    criado_por_usuario_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
    )
    tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    valor_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    data: Mapped[date] = mapped_column(Date, nullable=False)
    descricao: Mapped[str] = mapped_column(String(200), nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    projeto: Mapped[ProjetoORM | None] = relationship()


class OrcamentoProjetoORM(Base):
    """Tabela `orcamentos_projeto`: teto planejado 1:1 por Projeto (0050)."""

    __tablename__ = "orcamentos_projeto"
    __table_args__ = (
        CheckConstraint(
            "valor_planejado_centavos > 0 AND valor_planejado_centavos <= 99999999999",
            name="ck_orcamentos_projeto_valor",
        ),
    )

    projeto_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projetos.id", ondelete="CASCADE"),
        primary_key=True,
    )
    valor_planejado_centavos: Mapped[int] = mapped_column(BigInteger, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
