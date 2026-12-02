"""Cria tabelas epicos e reunioes e adiciona epico_id em tarefas (0048).

Revision ID: 0006_prazos_epicos_reunioes
Revises: 0005_gestao_tarefas
Create Date: 2026-11-29 21:10:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_prazos_epicos_reunioes"
down_revision: str | Sequence[str] | None = "0005_gestao_tarefas"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabelas epicos e reunioes e adiciona epico_id em tarefas."""
    op.create_table(
        "epicos",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "projeto_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projetos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="planejamento",
            nullable=False,
        ),
        sa.Column("data_inicio", sa.Date(), nullable=True),
        sa.Column("data_alvo", sa.Date(), nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "atualizado_em",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('planejamento', 'em_andamento', 'concluido', 'cancelado')",
            name="ck_epicos_status",
        ),
        sa.CheckConstraint(
            "data_alvo IS NULL OR data_inicio IS NULL OR data_alvo >= data_inicio",
            name="ck_epicos_alvo_apos_inicio",
        ),
        sa.CheckConstraint(
            "descricao IS NULL OR LENGTH(descricao) <= 5000",
            name="ck_epicos_descricao_limite",
        ),
    )
    op.create_index("ix_epicos_projeto_id", "epicos", ["projeto_id"])
    op.create_index("ix_epicos_status", "epicos", ["status"])
    op.create_index("ix_epicos_criado_em", "epicos", ["criado_em"])
    op.create_index("ix_epicos_projeto_status", "epicos", ["projeto_id", "status"])

    # Adicionar epico_id em tarefas
    with op.batch_alter_table("tarefas") as batch_op:
        batch_op.add_column(
            sa.Column(
                "epico_id",
                sa.Uuid(as_uuid=True),
                sa.ForeignKey(
                    "epicos.id",
                    ondelete="SET NULL",
                    name="fk_tarefas_epico_id",
                ),
                nullable=True,
            )
        )
        batch_op.create_index("ix_tarefas_epico_id", ["epico_id"])

    # Criar reunioes
    op.create_table(
        "reunioes",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "espaco_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("espacos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "projeto_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projetos.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "criado_por_usuario_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("titulo", sa.String(length=150), nullable=False),
        sa.Column("data_inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_fim", sa.DateTime(timezone=True), nullable=False),
        sa.Column("link_url", sa.String(length=2048), nullable=True),
        sa.Column("pauta", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="agendada",
            nullable=False,
        ),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('agendada', 'realizada', 'cancelada')",
            name="ck_reunioes_status",
        ),
        sa.CheckConstraint(
            "data_fim >= data_inicio",
            name="ck_reunioes_fim_apos_inicio",
        ),
        sa.CheckConstraint(
            "pauta IS NULL OR LENGTH(pauta) <= 5000",
            name="ck_reunioes_pauta_limite",
        ),
    )
    op.create_index("ix_reunioes_espaco_id", "reunioes", ["espaco_id"])
    op.create_index("ix_reunioes_projeto_id", "reunioes", ["projeto_id"])
    op.create_index("ix_reunioes_data_inicio", "reunioes", ["data_inicio"])
    op.create_index("ix_reunioes_status", "reunioes", ["status"])
    op.create_index("ix_reunioes_espaco_inicio", "reunioes", ["espaco_id", "data_inicio"])


def downgrade() -> None:
    """Reverte criacao das tabelas reunioes, epicos e coluna em tarefas."""
    op.drop_table("reunioes")

    with op.batch_alter_table("tarefas") as batch_op:
        batch_op.drop_index("ix_tarefas_epico_id")
        batch_op.drop_constraint("fk_tarefas_epico_id", type_="foreignkey")
        batch_op.drop_column("epico_id")

    op.drop_table("epicos")
