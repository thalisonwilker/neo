---
name: tasks
description: Decomposição e gates da feature 0052 (autenticação própria).
alwaysApply: false
---

# Tasks — Autenticação própria

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Domínio e casos de uso de contas, Sessão e Token de conta | AC-1, AC-2, AC-3, AC-4, AC-5, AC-7, AC-8, AC-9 | — | `uv run pytest tests/unit` | done |
| 2 | Repositórios, migration `0009`, Argon2id e envio de e-mail | AC-10, AC-15 | 1 | `uv run pytest tests/integration` | done |
| 3 | Rotas `/v1/auth/*`, cookie de Sessão e checagem de origem | AC-1, AC-4, AC-6, AC-7, AC-11 | 2 | `uv run pytest tests/e2e` | done |
| 4 | Painel: intermediário `/api/neo/*`, proteção de rotas e telas de conta | AC-6, AC-12, AC-14 | 3 | `cd web && npm run test` | done |
| 5 | Remover o Clerk de código, configuração, imagens e Compose | AC-13, AC-14 | 4 | `cd web && npx next build` | done |
| 6 | Verificação de ponta a ponta, revisão de segurança e documentação | AC-12, AC-13, AC-14, AC-15 | 5 | `node scripts/eval-spec-fidelity.mjs .` | done |

## Divergências (SPEC_DEVIATION)
- Nenhuma.
