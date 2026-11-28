"""Fabrica de engine async, sessoes e health check do banco."""

from __future__ import annotations

from typing import Any

from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def criar_engine(database_url: str) -> AsyncEngine:
    """Cria uma AsyncEngine SQLAlchemy para PostgreSQL ou SQLite async."""
    engine = create_async_engine(database_url, pool_pre_ping=True)
    if database_url.startswith("sqlite"):

        @event.listens_for(engine.sync_engine, "connect")
        def _ativar_chaves_estrangeiras(dbapi_conn: Any, _connection_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def criar_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Cria uma fabrica de AsyncSession com expire_on_commit=False."""
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def verificar_conexao_banco(engine: AsyncEngine) -> bool:
    """Executa consulta leve (`SELECT 1`) para checar disponibilidade do banco."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except (SQLAlchemyError, OSError, TimeoutError):
        return False
