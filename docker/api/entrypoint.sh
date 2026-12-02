#!/bin/sh
# Aplica as migrations e sobe a API. Use NEO_RUN_MIGRATIONS=false para pular as migrations.
set -eu

if [ "${NEO_RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "[neo-api] aplicando migrations (alembic upgrade head)"
  alembic upgrade head
fi

echo "[neo-api] iniciando uvicorn na porta ${PORT:-8000}"
exec uvicorn neo.interfaces.api.app:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers
