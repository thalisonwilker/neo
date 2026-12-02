"""Tarefas passam a pertencer ao Espaco; projeto_id vira opcional (0049).

Revision ID: 0007_tarefas_avulsas
Revises: 0006_prazos_epicos_reunioes
Create Date: 2026-12-01 09:00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_tarefas_avulsas"
down_revision: str | Sequence[str] | None = "0006_prazos_epicos_reunioes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Adiciona espaco_id (backfill via projeto), torna projeto_id nulo e ajusta idempotencia.

    Usa `batch_alter_table` para funcionar tambem no SQLite dos testes.
    """
    with op.batch_alter_table("tarefas") as batch:
        batch.add_column(sa.Column("espaco_id", sa.Uuid(as_uuid=True), nullable=True))
    op.execute(
        "UPDATE tarefas SET espaco_id = "
        "(SELECT projetos.espaco_id FROM projetos WHERE projetos.id = tarefas.projeto_id)"
    )
    with op.batch_alter_table("tarefas") as batch:
        batch.alter_column("espaco_id", existing_type=sa.Uuid(as_uuid=True), nullable=False)
        batch.alter_column("projeto_id", existing_type=sa.Uuid(as_uuid=True), nullable=True)
        batch.create_foreign_key(
            "fk_tarefas_espaco_id", "espacos", ["espaco_id"], ["id"], ondelete="CASCADE"
        )
        batch.create_index("ix_tarefas_espaco_id", ["espaco_id"])
        batch.create_index("ix_tarefas_espaco_status", ["espaco_id", "status"])
        batch.drop_constraint("uq_tarefas_projeto_chave_idempotencia", type_="unique")
        batch.create_unique_constraint(
            "uq_tarefas_espaco_chave_idempotencia", ["espaco_id", "chave_idempotencia"]
        )


def downgrade() -> None:
    """Reverte; tarefas avulsas (sem projeto) sao removidas por nao caberem no esquema antigo."""
    op.execute("DELETE FROM tarefas WHERE projeto_id IS NULL")
    with op.batch_alter_table("tarefas") as batch:
        batch.drop_constraint("uq_tarefas_espaco_chave_idempotencia", type_="unique")
        batch.create_unique_constraint(
            "uq_tarefas_projeto_chave_idempotencia", ["projeto_id", "chave_idempotencia"]
        )
        batch.alter_column("projeto_id", existing_type=sa.Uuid(as_uuid=True), nullable=False)
        batch.drop_index("ix_tarefas_espaco_status")
        batch.drop_index("ix_tarefas_espaco_id")
        batch.drop_constraint("fk_tarefas_espaco_id", type_="foreignkey")
        batch.drop_column("espaco_id")
