"""Cria lancamentos e orcamentos_projeto para Orcamentos de Projetos (0050).

Revision ID: 0008_orcamentos
Revises: 0007_tarefas_avulsas
Create Date: 2026-12-01 14:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_orcamentos"
down_revision: str | Sequence[str] | None = "0007_tarefas_avulsas"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria as tabelas do contexto Orcamentos."""
    op.create_table(
        "lancamentos",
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
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("valor_centavos", sa.BigInteger(), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column("descricao", sa.String(200), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("tipo IN ('receita', 'despesa')", name="ck_lancamentos_tipo"),
        sa.CheckConstraint(
            "valor_centavos > 0 AND valor_centavos <= 99999999999",
            name="ck_lancamentos_valor_faixa",
        ),
        sa.CheckConstraint("LENGTH(descricao) BETWEEN 1 AND 200", name="ck_lancamentos_descricao"),
    )
    op.create_index("ix_lancamentos_espaco_id", "lancamentos", ["espaco_id"])
    op.create_index("ix_lancamentos_projeto_id", "lancamentos", ["projeto_id"])
    op.create_index("ix_lancamentos_espaco_data", "lancamentos", ["espaco_id", "data"])

    op.create_table(
        "orcamentos_projeto",
        sa.Column(
            "projeto_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("projetos.id", ondelete="CASCADE"),
            primary_key=True,
            nullable=False,
        ),
        sa.Column("valor_planejado_centavos", sa.BigInteger(), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "valor_planejado_centavos > 0 AND valor_planejado_centavos <= 99999999999",
            name="ck_orcamentos_projeto_valor",
        ),
    )


def downgrade() -> None:
    """Remove as tabelas do contexto Orcamentos."""
    op.drop_table("orcamentos_projeto")
    op.drop_index("ix_lancamentos_espaco_data", table_name="lancamentos")
    op.drop_index("ix_lancamentos_projeto_id", table_name="lancamentos")
    op.drop_index("ix_lancamentos_espaco_id", table_name="lancamentos")
    op.drop_table("lancamentos")
