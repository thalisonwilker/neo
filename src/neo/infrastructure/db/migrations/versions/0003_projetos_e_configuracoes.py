"""Cria tabelas projetos e projeto_configuracoes do contexto Projetos (0044).

Revision ID: 0003_projetos_e_configuracoes
Revises: 0002_espaco_meta_e_agentes
Create Date: 2026-11-28 17:25:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_projetos_e_configuracoes"
down_revision: str | Sequence[str] | None = "0002_espaco_meta_e_agentes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabelas normalizadas de Projeto e Configuracao 1:1 com integridade referencial."""
    op.create_table(
        "projetos",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("espaco_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("criado_por_usuario_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("chave_idempotencia", sa.String(length=128), nullable=True),
        sa.Column("hash_idempotencia", sa.String(length=64), nullable=True),
        sa.Column("nome", sa.String(length=100), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("objetivo", sa.Text(), nullable=True),
        sa.Column("tipo", sa.String(length=40), nullable=False),
        sa.Column("ciclo_vida", sa.String(length=30), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("prioridade", sa.String(length=20), nullable=False),
        sa.Column("metodologia", sa.String(length=30), nullable=False),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("prazo_final", sa.Date(), nullable=True),
        sa.Column("data_encerramento", sa.DateTime(timezone=True), nullable=True),
        sa.Column("estimativa_horas", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("meta_semanal_horas", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "tipo IN ('desenvolvimento_software', 'comercial', 'operacional', "
            "'pesquisa', 'marketing', 'personalizado')",
            name="ck_projetos_tipo",
        ),
        sa.CheckConstraint(
            "ciclo_vida IN ('prazo_definido', 'evolucao_continua')",
            name="ck_projetos_ciclo_vida",
        ),
        sa.CheckConstraint(
            "status IN ('planejamento', 'em_andamento', 'pausado', "
            "'concluido', 'cancelado', 'arquivado')",
            name="ck_projetos_status",
        ),
        sa.CheckConstraint(
            "prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_projetos_prioridade",
        ),
        sa.CheckConstraint(
            "metodologia IN ('kanban', 'scrum', 'lista_tarefas', 'personalizada')",
            name="ck_projetos_metodologia",
        ),
        sa.CheckConstraint(
            "prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio",
            name="ck_projetos_prazo_apos_inicio",
        ),
        sa.CheckConstraint(
            "estimativa_horas IS NULL OR estimativa_horas >= 0",
            name="ck_projetos_estimativa_nao_negativa",
        ),
        sa.CheckConstraint(
            "meta_semanal_horas IS NULL OR (meta_semanal_horas >= 0 AND meta_semanal_horas <= 168)",
            name="ck_projetos_meta_semanal_faixa",
        ),
        sa.CheckConstraint(
            "(ciclo_vida = 'prazo_definido' AND meta_semanal_horas IS NULL) "
            "OR (ciclo_vida = 'evolucao_continua' AND prazo_final IS NULL)",
            name="ck_projetos_ciclo_vida_campos",
        ),
        sa.ForeignKeyConstraint(
            ["criado_por_usuario_id"],
            ["usuarios.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["espaco_id"], ["espacos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "espaco_id",
            "chave_idempotencia",
            name="uq_projetos_espaco_chave_idempotencia",
        ),
    )
    op.create_index("ix_projetos_espaco_id", "projetos", ["espaco_id"], unique=False)
    op.create_index(
        "ix_projetos_criado_por_usuario_id",
        "projetos",
        ["criado_por_usuario_id"],
        unique=False,
    )

    op.create_table(
        "projeto_configuracoes",
        sa.Column("projeto_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("tarefas", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("epicos", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("roadmap", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("controle_horas", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("documentacao", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("controle_financeiro", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("git_deploys", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("agentes_skills", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("workflows_automacoes", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["projeto_id"], ["projetos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("projeto_id"),
    )


def downgrade() -> None:
    """Remove tabelas de configuracao e projetos de forma aditiva/reversivel."""
    op.drop_table("projeto_configuracoes")
    op.drop_index("ix_projetos_criado_por_usuario_id", table_name="projetos")
    op.drop_index("ix_projetos_espaco_id", table_name="projetos")
    op.drop_table("projetos")
