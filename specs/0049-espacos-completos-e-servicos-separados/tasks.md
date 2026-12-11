---
name: tasks
description: Decomposição e gates da feature 0049 (Espaços completos e serviços separados).
alwaysApply: false
---

# Tasks — Espaços completos e serviços separados

> **Registro retroativo (2026-12-10):** escrito depois da implementação (commit `cf67b4d`, conjunto
> 0047–0050), para rastrear spec → task → gate. Não houve um commit por task.

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Tarefa pertence ao Espaço e `projeto_id` opcional: migration `0007_tarefas_avulsas` | AC-6 | — | `NEO_DATABASE_URL=sqlite+aiosqlite:////tmp/neo-0049.db sh -c 'uv run alembic upgrade head && uv run alembic downgrade 0006_prazos_epicos_reunioes'` | parcial (SQLite) |
| 2 | Regras por tipo de Espaço na API: Projetos em Trabalho/Pessoal, Tarefas avulsas em Estudos/Hobbies, idempotência por Espaço | AC-1, AC-2, AC-3 | 1 | `uv run pytest tests/e2e/test_api_tarefas_por_tipo_espaco.py` | done |
| 3 | Prazos fora do Trabalho e endpoint de projetos elegíveis | AC-8, AC-9 | 2 | `uv run pytest tests/e2e/test_api_tarefas_por_tipo_espaco.py && (cd web && npx vitest run src/features/prazos)` | done |
| 4 | Navegação do painel por tipo de Espaço | AC-4 | — | `cd web && npx vitest run src/features/espacos/navegacao.test.ts src/components/layout/navegacao-trabalho.test.tsx` | done |
| 5 | Modal de Nova Tarefa, filtro por projeto e "Transferir" condicionados ao tipo de Espaço | AC-5 | 2 | falta teste do caso sem projeto (`modal-nova-tarefa.test.tsx` cobre só o caso com projeto) | parcial |
| 6 | Serviços separados no `docker compose`: migrations no start, `/health` e CORS restrito | AC-7 | 1 | `uv run pytest tests/e2e/test_api_identidade.py tests/unit/test_api_settings.py` e `docker compose --env-file .env.compose config --services` | parcial (sem subir os containers) |


## Pendências de verificação
- AC-5: não há teste automatizado de Estudos/Hobbies no modal nem em `tarefas-view`.
- AC-6: a spec cita PostgreSQL 17 e SQLite; em 2026-12-10 só o SQLite foi reexecutado.
- AC-7: em 2026-12-10 o Docker estava parado; foram conferidos a definição dos serviços e os testes de CORS/health.

## Divergências (SPEC_DEVIATION)
- Nenhuma registrada.
