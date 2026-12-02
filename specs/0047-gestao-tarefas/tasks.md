---
name: tasks
description: Decomposição e gates da feature 0047 — Gestão de Tarefas.
alwaysApply: false
---

# Tasks — 0047-gestao-tarefas

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e possui um gate executável.

## Plano de Implementação

| # | Task | Cobre AC | Depende de | Gate (comando executável) | Status |
|---|---|---|---|---|---|
| 1 | Modelar agregado `Tarefa`, enums de status/prioridade, limites de campos (1..150, 5000, 9999.99), consistência de `concluido_em`, cálculo de atraso em `America/Sao_Paulo` e portas no domínio (`neo.domain.tarefas`) | AC-3, AC-6, AC-9, AC-13, AC-14 | — | `uv run pytest tests/unit/domain/test_tarefas.py -v` | done |
| 2 | Implementar casos de uso na aplicação (`CriarTarefa` com `Idempotency-Key`, `ListarTarefas`, `ObterTarefa`, `EditarTarefa`, `AlterarStatusTarefa`, `TransferirTarefa`, `ExcluirTarefa`, `ObterIndicadores` com percentual e fuso) e ACL | AC-3, AC-4, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12, AC-13, AC-14 | 1 | `uv run pytest tests/unit/application/test_tarefas_use_cases.py -v` | done |
| 3 | Criar modelo ORM `TarefaORM` com colunas de idempotência, limites, foreign keys com CASCADE, constraints SQL e migração Alembic `0005_gestao_tarefas` | AC-3, AC-6, AC-14 | 1 | `uv run alembic upgrade head` | done |
| 4 | Implementar repositório `SQLAlchemyRepositorioDeTarefas` com `joinedload` (prevenção N+1), paginação padronizada (página 1, padrão 20, max 100, 422 em inválidos), ordenação determinística com desempate por `id` e agregação SQL | AC-7, AC-8, AC-13, AC-14 | 2, 3 | `uv run pytest tests/integration/test_tarefas_repo.py -v` | done |
| 5 | Implementar rotas FastAPI REST `/v1/espacos/{espaco_id}/tarefas*` com contratos HTTP padronizados (401, 403, 404 neutro, 409, 422) e injeção de dependências | AC-1, AC-3, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12, AC-13, AC-14 | 4 | `uv run pytest tests/e2e/test_api_tarefas.py -v` | done |
| 6 | Integrar navegação do Espaço Trabalho: habilitar `Home → Tarefas` na sidebar contextual, botão "Tarefas" em Todos os Projetos e aba "Tarefas" na Visão Geral do Projeto (sem expor links inexistentes) | AC-1, AC-2, AC-14 | — | `npm --prefix web test web/src/features/espacos web/src/features/projetos` | done |
| 7 | Implementar componentes de UI da listagem de tarefas: cabeçalho com indicadores reais completos (incluindo percentual e atrasadas), barra de busca/filtros, tabela compacta, seletor de status inline e paginação padronizada (com reset ao filtrar) | AC-7, AC-8, AC-9, AC-13, AC-14 | 5, 6 | `npm --prefix web test web/src/features/tarefas` | done |
| 8 | Implementar modal "Nova Tarefa" (com auto-seleção contextual de projeto e idempotência), modal de edição, diálogo de transferência de projeto e diálogo de exclusão confirmada | AC-3, AC-4, AC-5, AC-10, AC-11, AC-14 | 7 | `npm --prefix web test web/src/features/tarefas` | done |
| 9 | Implementar a página principal `/dashboard/espacos/[id]/tarefas` com preservação de tarefas existentes quando não houver projetos elegíveis e aviso educativo no botão de criação | AC-1, AC-5, AC-12, AC-14 | 7, 8 | `npm --prefix web test web/src/app/dashboard/espacos/[id]/tarefas` | done |
| 10 | Integrar indicadores reais de tarefas no Dashboard do Espaço Trabalho e na Visão Geral do Projeto, com atualização reativa imediata após mutações | AC-13, AC-14 | 9 | `npm --prefix web test web/src/features/espacos web/src/features/projetos` | done |
| 11 | Registrar ADR-0013, atualizar `docs/glossary.md`, `docs/architecture/context-map.md` e `docs/STATE.md` | Todos | 1..10 | `uv run ruff check . && uv run mypy src` | done |
| 12 | Implementar visualização em Quadro Kanban (`tarefas-kanban-board.tsx`) com 5 colunas por status, alternador [Lista] [Kanban], drag-and-drop HTML5 nativo e movimentação rápida de status | AC-15 | 7, 8 | `npm --prefix web test web/src/features/tarefas` | done |

---

## Plano de Testes

- **Testes Unitários:**
  - Invariantes do agregado `Tarefa`: obrigatoriedade de `projeto_id`, limites de título (1..150) e descrição (até 5000), estimativa válida (`>= 0.00` e `<= 9999.99`), temporalidade de prazos (`prazo_final >= data_inicio`).
  - Lógica de transição de status: criação em `concluida` grava `concluido_em`, transição para `concluida` grava `concluido_em`, saída de `concluida` limpa para `None`, updates mantendo status preservam timestamp original.
  - Cálculo de atraso: verificação com fuso horário `America/Sao_Paulo`, confirmando que tarefas sem prazo nunca atrasam e tarefas concluídas/canceladas não atrasam.
  - Casos de uso de aplicação: validação de elegibilidade do projeto (recurso `tarefas: true` e status em `planejamento`, `em_andamento`, `pausado`), bloqueio com HTTP 422 em status concluído/cancelado/arquivado ou sem o recurso, validação de transferência no mesmo Espaço e idempotência SHA-256.
- **Testes de Integração:**
  - Repositório SQLAlchemy: persistência com carregamento eagerly planejado (`joinedload`), paginação determinística (reset para página 1, default 20, max 100, desempate por `id`), filtros combinados e agregação nativa de indicadores e percentual de conclusão (com denominador zero tratado para `0.0%`).
  - Verificação de constraint de foreign key com `ON DELETE CASCADE`.
- **Testes de Aceite / E2E (API e Web):**
  - Rotas FastAPI cobrindo todos os contratos HTTP: 401 (sem auth), 403 (sem permissão), 404 (neutro anti-enumeração para terceiros), 409 (conflito de idempotência), 422 (invariantes ou projeto inelegível), 200 (replay idempotente ou consulta) e 201 (criação).
  - Testes de renderização Web com `@testing-library/react` cobrindo responsividade, acessibilidade (atributos ARIA, foco por teclado), feedback inline de erro e diálogo de confirmação.

---

## Divergências (SPEC_DEVIATION)
*(Nenhuma divergência registrada).*

---

## Checklist de Definition of Ready (Gate da Spec)
- [x] Problema, público e métricas definidos (`product.md`)
- [x] Contratos HTTP padronizados (401, 403, 404, 409, 422) (`spec.md`)
- [x] Elegibilidade de projetos com status ativos e recurso habilitado formalizada (`spec.md`, `domain.md`)
- [x] Idempotência e limites de campos alinhados à 0044 (`design.md`, `spec.md`)
- [x] Consistência de ciclo de vida de `concluido_em` especificada (`domain.md`, `spec.md`)
- [x] Transferência entre projetos elegíveis do mesmo Espaço documentada (`spec.md`)
- [x] Preservação de operações em tarefas de projetos desabilitados garantida (`spec.md`)
- [x] Paginação padronizada conforme 0045 com ordenação determinística (`spec.md`)
- [x] Indicadores completos com fuso horário `America/Sao_Paulo` e percentual de conclusão (`spec.md`)
- [x] Preservação de tarefas existentes mesmo sem projetos elegíveis para novos cadastros (`spec.md`)
- [x] AC-13 (Indicadores) e AC-14 (Qualidade, N+1, multi-tenant) detalhados (`spec.md`)
- [x] Decomposição de tasks com gates executáveis mapeados para cada AC (`tasks.md`)
