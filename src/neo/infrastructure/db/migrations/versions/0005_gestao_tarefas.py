"""Cria tabela tarefas para o modulo de Gestao de Tarefas (0047).

Revision ID: 0005_gestao_tarefas
Revises: 0004_config_modulo_projetos
Create Date: 2026-11-29 17:30:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_gestao_tarefas"
down_revision: str | Sequence[str] | None = "0004_config_modulo_projetos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabela tarefas com constraints, foreign keys e indices otimizados."""
    op.create_table(
        "tarefas",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "projeto_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projetos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "criado_por_usuario_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chave_idempotencia", sa.String(length=128), nullable=True),
        sa.Column("hash_idempotencia", sa.String(length=64), nullable=True),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="pendente",
            nullable=False,
        ),
        sa.Column(
            "prioridade",
            sa.String(length=20),
            server_default="normal",
            nullable=False,
        ),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("prazo_final", sa.Date(), nullable=True),
        sa.Column("estimativa_horas", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("concluido_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "projeto_id",
            "chave_idempotencia",
            name="uq_tarefas_projeto_chave_idempotencia",
        ),
        sa.CheckConstraint(
            "status IN ('pendente', 'em_andamento', 'bloqueada', 'concluida', 'cancelada')",
            name="ck_tarefas_status",
        ),
        sa.CheckConstraint(
            "prioridade IN ('baixa', 'normal', 'alta', 'urgente')",
            name="ck_tarefas_prioridade",
        ),
        sa.CheckConstraint(
            "prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio",
            name="ck_tarefas_prazo_apos_inicio",
        ),
        sa.CheckConstraint(
            "estimativa_horas IS NULL OR (estimativa_horas >= 0 AND estimativa_horas <= 9999.99)",
            name="ck_tarefas_estimativa_nao_negativa",
        ),
        sa.CheckConstraint(
            "descricao IS NULL OR LENGTH(descricao) <= 5000",
            name="ck_tarefas_descricao_limite",
        ),
    )
    op.create_index("ix_tarefas_projeto_id", "tarefas", ["projeto_id"])
    op.create_index("ix_tarefas_criado_por_usuario_id", "tarefas", ["criado_por_usuario_id"])
    op.create_index("ix_tarefas_status", "tarefas", ["status"])
    op.create_index("ix_tarefas_prazo_final", "tarefas", ["prazo_final"])
    op.create_index("ix_tarefas_criado_em", "tarefas", ["criado_em"])
    op.create_index("ix_tarefas_projeto_status", "tarefas", ["projeto_id", "status"])


def downgrade() -> None:
    """Remove a tabela tarefas e seus indices."""
    op.drop_index("ix_tarefas_projeto_status", table_name="tarefas")
    op.drop_index("ix_tarefas_criado_em", table_name="tarefas")
    op.drop_index("ix_tarefas_prazo_final", table_name="tarefas")
    op.drop_index("ix_tarefas_status", table_name="tarefas")
    op.drop_index("ix_tarefas_criado_por_usuario_id", table_name="tarefas")
    op.drop_index("ix_tarefas_projeto_id", table_name="tarefas")
    op.drop_table("tarefas")
