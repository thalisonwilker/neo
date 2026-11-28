---
name: tasks
description: Decomposição executável e gates da feature 0044 — Cadastro de Projetos no Espaço Trabalho.
alwaysApply: false
---

# Tasks — Cadastro de Projetos no Espaço Trabalho

> Decomposição prevista da implementação após aprovação de `product.md`, `design.md`, `domain.md` e `spec.md`.
> Cada task mapeia para os critérios `AC-N` e possui um gate executável conforme [TESTING.md](../../docs/engineering/TESTING.md).

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Modelar bounded context `domain/projetos/` (`Projeto`, `ConfiguracaoDeProjeto`, value objects, enums, exceções e portas) + testes de unidade | AC-2, AC-3, AC-4, AC-5 | — | `uv run pytest tests/unit/domain/test_projetos.py -v` | done |
| 2 | Implementar casos de uso `application/projetos/` (`CriarProjeto`, `ObterProjeto`) e eventos em memória + testes de aplicação | AC-3, AC-5, AC-6 | 1 | `uv run pytest tests/unit/application/test_projetos_use_cases.py -v` | done |
| 3 | Criar modelos ORM (`ProjetoORM`, `ProjetoConfiguracaoORM`), migration `0003_projetos_e_configuracoes`, `RepositorioDeProjetosSQLAlchemy` e ACL `LeitorDeEspacoSQLAlchemy` + testes de integração e rollback | AC-5, AC-6, AC-8 | 1, 2 | `uv run pytest tests/integration/test_projetos_repo.py -v` | done |
| 4 | Expor endpoints `/v1/espacos/{id}/projetos*` em FastAPI (`routes.py`, `schemas.py`, `error_handlers.py`, `app.py` CORS `Idempotency-Key`) + testes E2E de contrato e isolamento | AC-3, AC-5, AC-6, AC-8 | 2, 3 | `uv run pytest tests/e2e/test_api_projetos.py -v` | done |
| 5 | Atualizar cliente `neo-client.ts`, habilitar `Projetos → Criar novo Projeto` apenas para `trabalho` em `navegacao.ts` e auto-expandir grupo ativo em `AppSidebar` `[P]` | AC-1, AC-5, AC-7 | 4 | `cd web && npx vitest run src/components/layout/navegacao-trabalho.test.tsx src/lib/api/neo-client.test.ts` | done |
| 6 | Implementar regras puras e catálogos do cadastro em `web/src/features/projetos/projeto-rules.ts` + testes unitários `[P]` | AC-2, AC-3, AC-4 | 4 | `cd web && npx vitest run src/features/projetos/projeto-rules.test.ts` | done |
| 7 | Construir página `/dashboard/espacos/[id]/projetos/novo` com wizard de 4 etapas, proteção contra alterações não salvas, acessibilidade e estado de carregamento | AC-1, AC-2, AC-3, AC-4, AC-7, AC-8 | 5, 6 | `cd web && npx vitest run src/features/projetos/components/criar-projeto-wizard.test.tsx` | done |
| 8 | Construir página `/dashboard/espacos/[id]/projetos/[projetoId]` (visão geral pós-criação, `"Sem prazo definido"`, abas `"Em breve"`, diferenciação `"Espaço não encontrado"` vs `"Projeto não encontrado"`) e atualizar `EspacoDashboard` com `projetos_ativos` real | AC-5, AC-6, AC-7, AC-8 | 5, 6 | `cd web && npx vitest run src/features/projetos/components/projeto-visao-geral.test.tsx src/features/espacos/components/espaco-dashboard.test.tsx` | done |
| 9 | Atualizar pontualmente `specs/0042-navegacao-espaco-trabalho/spec.md`, `docs/glossary.md`, `docs/architecture/context-map.md`, criar `ADR-0012` e atualizar `docs/STATE.md` | AC-1, AC-8 | 7, 8 | `node scripts/audit-esteira.mjs .` | done |
| 10 | Executar suíte completa de gates (Ruff, Mypy, Pytest + cobertura > 90%, Vitest + cobertura > 90%, typecheck, oxlint, oxfmt, `next build`, `mkdocs build --strict`) | AC-8 | 9 | `uv run ruff check . && uv run mypy src && uv run pytest --cov=neo.domain.projetos --cov-fail-under=90 && cd web && npm run typecheck && npx oxlint && npx oxfmt --check src vitest.config.mts vitest.setup.ts && npx vitest run --coverage && npx next build` | done |

## Plano de teste
- **Unidade (Backend + Frontend):** invariantes de ciclo de vida, datas, horas não negativas, `meta_semanal_horas <= 168`, normalização de descrição/objetivo, sugestão automática para Software, defaults dos 9 recursos e cálculo de dirty state.
- **Integração:** migration `0003` (upgrade/downgrade), persistência SQLAlchemy e rollback atômico simulando falha na gravação de `projeto_configuracoes`.
- **Contrato e Aceite:** um teste por critério (`AC-1` a `AC-8`) cobrindo `POST`/`GET` FastAPI, `Idempotency-Key`, isolamento entre Usuários e Espaços, fluxo completo do wizard de 4 etapas e visão geral pós-criação em Vitest.

## Divergências (SPEC_DEVIATION)
> Nenhuma prevista. Qualquer alteração de contrato durante a implementação deve ser registrada aqui antes de prosseguir.

## Checklist de Definition of Done
- [x] Todos os AC verdes **pelo gate executável** (cobertura > 90%)
- [x] Análise estática limpa (`ruff`, `mypy`, `typecheck`, `oxlint`, `oxfmt`)
- [x] Nenhum `SPEC_DEVIATION` pendente
- [x] `ADR-0012` registrado em `docs/architecture/adr/`
- [x] [docs/glossary.md](../../docs/glossary.md) e [docs/architecture/context-map.md](../../docs/architecture/context-map.md) atualizados
- [x] Spec `0044` e evolução pontual da `0042` alinhadas ao implementado
- [x] [docs/STATE.md](../../docs/STATE.md) atualizado
