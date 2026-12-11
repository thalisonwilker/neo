"""Autenticacao propria no lugar do Clerk (0052).

DESTRUTIVA: apaga os Usuarios existentes e tudo o que pertence a eles (decisao do mantenedor).

Revision ID: 0009_autenticacao_propria
Revises: 0008_orcamentos
Create Date: 2026-12-10 12:00:00
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "0009_autenticacao_propria"
down_revision: str | Sequence[str] | None = "0008_orcamentos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Filhas antes das maes, para nao depender de cascata (SQLite).
_DADOS_DE_USUARIO = (
    "lancamentos",
    "orcamentos_projeto",
    "reunioes",
    "tarefas",
    "epicos",
    "projeto_configuracoes",
    "projetos",
    "espaco_projetos_configuracoes",
    "espacos",
    "usuarios",
)


def _apagar_dados() -> None:
    for tabela in _DADOS_DE_USUARIO:
        op.execute(sa.text(f"DELETE FROM {tabela}"))


def _token_table(nome: str, *extras: sa.Column[Any]) -> None:
    op.create_table(
        nome,
        sa.Column("token_hash", sa.String(64), primary_key=True, nullable=False),
        sa.Column(
            "usuario_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        *extras,
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(f"ix_{nome}_usuario_id", nome, ["usuario_id"])


def upgrade() -> None:
    _apagar_dados()
    op.drop_index("ix_usuarios_clerk_user_id", table_name="usuarios")
    with op.batch_alter_table("usuarios") as batch:
        batch.drop_column("clerk_user_id")
        batch.add_column(sa.Column("senha_hash", sa.String(255), nullable=False))
        batch.add_column(sa.Column("email_confirmado_em", sa.DateTime(timezone=True)))
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)

    _token_table("sessoes")
    _token_table("tokens_de_conta", sa.Column("finalidade", sa.String(20), nullable=False))
    op.create_table(
        "tentativas",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("chave", sa.String(270), nullable=False),
        sa.Column("em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_tentativas_chave", "tentativas", ["chave"])
    op.drop_table("emails_autorizados")


def downgrade() -> None:
    _apagar_dados()
    op.create_table(
        "emails_autorizados",
        sa.Column("email", sa.String(254), primary_key=True, nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.drop_table("tentativas")
    op.drop_table("tokens_de_conta")
    op.drop_table("sessoes")
    op.drop_index("ix_usuarios_email", table_name="usuarios")
    with op.batch_alter_table("usuarios") as batch:
        batch.drop_column("email_confirmado_em")
        batch.drop_column("senha_hash")
        batch.add_column(sa.Column("clerk_user_id", sa.String(255), nullable=False))
    op.create_index("ix_usuarios_clerk_user_id", "usuarios", ["clerk_user_id"], unique=True)
