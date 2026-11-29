"""Cria tabela espaco_projetos_configuracoes para configuracoes globais do modulo Projetos (0046).

Revision ID: 0004_configuracoes_modulo_projetos
Revises: 0003_projetos_e_configuracoes
Create Date: 2026-11-29 15:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_configuracoes_modulo_projetos"
down_revision: str | Sequence[str] | None = "0003_projetos_e_configuracoes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabela de configuracoes do modulo Projetos por Espaco com defaults e constraints."""
    op.create_table(
        "espaco_projetos_configuracoes",
        sa.Column("espaco_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "padrao_tipo",
            sa.String(length=40),
            server_default="desenvolvimento_software",
            nullable=False,
        ),
        sa.Column(
            "padrao_ciclo_vida",
            sa.String(length=30),
            server_default="evolucao_continua",
            nullable=False,
        ),
        sa.Column(
            "padrao_metodologia",
            sa.String(length=30),
            server_default="kanban",
            nullable=False,
        ),
        sa.Column(
            "padrao_prioridade",
            sa.String(length=20),
            server_default="normal",
            nullable=False,
        ),
        # 9 recursos modulares padrao
        sa.Column("recurso_tarefas", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("recurso_epicos", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("recurso_roadmap", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("recurso_controle_horas", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("recurso_documentacao", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "recurso_controle_financeiro", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        sa.Column("recurso_git_deploys", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            "recurso_agentes_skills", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        sa.Column(
            "recurso_workflows_automacoes", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        # Politica de Carga Horaria
        sa.Column(
            "politica_carga_horaria",
            sa.String(length=20),
            server_default="alerta",
            nullable=False,
        ),
        # Alertas de Prazo
        sa.Column("alertas_ativo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("alertas_dias_antecedencia", sa.Integer(), server_default="7", nullable=False),
        sa.Column("alertas_prazo_proximo", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("alertas_prazo_vencido", sa.Boolean(), server_default=sa.true(), nullable=False),
        # Visibilidade Padrao
        sa.Column(
            "visibilidade_status",
            sa.String(length=255),
            server_default="planejamento,em_andamento,pausado",
            nullable=False,
        ),
        # Politica de Arquivamento
        sa.Column("arquivamento_ativo", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("arquivamento_dias_conclusao", sa.Integer(), server_default="30", nullable=True),
        sa.Column(
            "arquivamento_dias_cancelamento", sa.Integer(), server_default="30", nullable=True
        ),
        sa.Column(
            "arquivamento_dias_inatividade", sa.Integer(), server_default="90", nullable=True
        ),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "politica_carga_horaria IN ('livre', 'alerta', 'restritiva')",
            name="ck_espaco_proj_cfg_politica",
        ),
        sa.CheckConstraint(
            "alertas_dias_antecedencia >= 1 AND alertas_dias_antecedencia <= 365",
            name="ck_espaco_proj_cfg_dias_alerta",
        ),
        sa.CheckConstraint(
            "padrao_tipo IN ('desenvolvimento_software', 'comercial', 'operacional', "
            "'pesquisa', 'marketing', 'personalizado')",
            name="ck_espaco_proj_cfg_padrao_tipo",
        ),
        sa.CheckConstraint(
            "padrao_ciclo_vida IN ('prazo_definido', 'evolucao_continua')",
            name="ck_espaco_proj_cfg_padrao_ciclo",
        ),
        sa.CheckConstraint(
            "padrao_metodologia IN ('kanban', 'scrum', 'lista_tarefas', 'personalizada')",
            name="ck_espaco_proj_cfg_padrao_metodo",
        ),
        sa.CheckConstraint(
            "padrao_prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_espaco_proj_cfg_padrao_prio",
        ),
        sa.ForeignKeyConstraint(["espaco_id"], ["espacos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("espaco_id"),
    )


def downgrade() -> None:
    """Remove tabela espaco_projetos_configuracoes de forma reversivel."""
    op.drop_table("espaco_projetos_configuracoes")
