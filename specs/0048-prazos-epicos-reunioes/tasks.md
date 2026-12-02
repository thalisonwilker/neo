---
name: tasks
description: Decomposição e gates da feature 0048 — Central de Prazos, Épicos e Reuniões do Espaço Trabalho.
alwaysApply: false
---

# Tasks — 0048-prazos-epicos-reunioes

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e possui um gate executável.

## Plano de Implementação

| # | Task | Cobre AC | Depende de | Gate (comando executável) | Status |
|---|---|---|---|---|---|
| 1 | Modelar entidades `Epico` e `Reuniao`, enums de status, invariantes de datas/URLs e portas no domínio | AC-4, AC-7 | — | `uv run pytest tests/unit/domain -v` | done |
| 2 | Implementar casos de uso na aplicação: CRUD de Épicos, cálculo de progresso de épicos, CRUD de Reuniões e consulta de prazos consolidados | AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9 | 1 | `uv run pytest tests/unit/application -v` | done |
| 3 | Criar modelos ORM `EpicoORM`, `ReuniaoORM`, coluna `epico_id` em `tarefas` e migração Alembic `0006_prazos_epicos_reunioes` | AC-4, AC-6, AC-7, AC-10 | 1 | `uv run alembic upgrade head` | done |
| 4 | Implementar repositórios SQLAlchemy com consultas agregadas de progresso de épicos e ordenação temporal de reuniões e prazos | AC-2, AC-5, AC-8 | 2, 3 | `uv run pytest tests/integration -v` | done |
| 5 | Implementar rotas FastAPI `/v1/espacos/{espaco_id}/prazos`, `/v1/espacos/{espaco_id}/epicos` e `/v1/espacos/{espaco_id}/reunioes` com schemas e tratamento de erros | AC-1..AC-11 | 4 | `uv run pytest tests/e2e -v` | done |
| 6 | Habilitar no menu lateral contextual da Home do Espaço Trabalho: `Prazos`, `Épicos` e `Reuniões` (`emBreve: false`) | AC-1 | — | `npm --prefix web test web/src/features/espacos` | done |
| 7 | Implementar página e componentes de Prazos (`/dashboard/espacos/[id]/prazos`) com agrupamento temporal e filtros por projeto | AC-2, AC-3 | 5, 6 | `npm --prefix web test web/src/features/prazos` | done |
| 8 | Implementar página e componentes de Épicos (`/dashboard/espacos/[id]/epicos`) com listagem, cards com progresso percentual e modal de criação/edição | AC-4, AC-5, AC-6 | 5, 6 | `npm --prefix web test web/src/features/epicos` | done |
| 9 | Integrar seletor opcional de Épicos nos modais de criação e edição de Tarefas | AC-10 | 8 | `npm --prefix web test web/src/features/tarefas` | done |
| 10 | Implementar página e componentes de Reuniões (`/dashboard/espacos/[id]/reunioes`) com abas Próximas/Histórico, modal e link rápido de chamada | AC-7, AC-8, AC-9 | 5, 6 | `npm --prefix web test web/src/features/reunioes` | done |
| 11 | Suíte completa de testes automatizados e validação de lint e tipos (`ruff`, `mypy`, `oxlint`, `tsc`) | AC-12 | 1..10 | `uv run ruff check . && uv run mypy src && npm --prefix web run lint` | done |
| 12 | Atualizar documentação viva do projeto (`context-map.md`, `glossary.md` e `STATE.md`) | AC-12 | 11 | `node scripts/audit-esteira.mjs .` | done |

---

## Plano de Testes
- **Testes Unitários:** Invariantes de datas em Épico e Reunião, transições de status, validação de URL do link de reunião, percentual ponderado de conclusão do épico.
- **Testes de Integração:** Persistência relacional, foreign keys com `ON DELETE CASCADE` para projetos e `ON DELETE SET NULL` para tarefas vinculadas a épicos.
- **Testes E2E (API):** Rotas FastAPI cobrindo 200, 201, 401, 403, 404 neutro e 422 em payloads inválidos.
- **Testes de Componentes (Frontend):** Testes de renderização com Vitest e Testing Library para cada uma das 3 telas, modais de criação/edição e filtros.
