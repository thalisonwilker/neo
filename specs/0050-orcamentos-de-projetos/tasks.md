---
name: tasks
description: Decomposição e gates da feature 0050 (Orçamentos de Projetos).
alwaysApply: false
---

# Tasks — Orçamentos de Projetos

> **Registro retroativo (2026-12-10):** escrito depois da implementação (commit `cf67b4d`, conjunto
> 0047–0050), para rastrear spec → task → gate. Não houve um commit por task.

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Navegação de Orçamentos no Espaço Trabalho (Dashboard, Receitas, Despesas, Saldo) | AC-1 | — | `cd web && npx vitest run src/features/espacos/navegacao.test.ts` | done |
| 2 | Contexto Orçamentos (domínio, repositório, migration `0008`) e CRUD de lançamentos com filtros e totais | AC-2, AC-3, AC-4 | — | `uv run pytest tests/e2e/test_api_orcamentos.py` | done |
| 3 | Resumo por mês e teto por Projeto | AC-5, AC-6 | 2 | `uv run pytest tests/e2e/test_api_orcamentos.py` | done |
| 4 | Segurança: isolamento por usuário, tipo de Espaço e autenticação | AC-7 | 2 | `uv run pytest tests/e2e/test_api_orcamentos.py` | done |
| 5 | Páginas do painel com valores em R$, edição, teto e estados de carregamento, vazio e erro | AC-8 | 1, 3 | `cd web && npx vitest run src/features/orcamentos` | done |


## Divergências (SPEC_DEVIATION)
- Nenhuma registrada.
