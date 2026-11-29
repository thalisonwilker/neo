---
name: tasks
description: Decomposição e gates da feature 0045 — Todos os Projetos.
alwaysApply: false
---

# Tasks — 0045-listar-projetos

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e possui um gate executável.

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|------|----------|------------|----------------|--------|
| 1 | Adicionar na porta `RepositorioDeProjetos` e domínio os critérios de listagem, ordenação determinística e contadores (`geral`, `filtrado`, `ativos`) | AC-2, AC-3, AC-8 | — | `uv run pytest tests/unit/domain/test_projetos.py -v` | done |
| 2 | Implementar caso de uso `ListarProjetos` na camada `application` com validação de Espaço via ACL e contratos de segurança (401, 403, 404, 409, 422) | AC-2, AC-3, AC-4, AC-8 | 1 | `uv run pytest tests/unit/application/test_listar_projetos.py -v` | done |
| 3 | Implementar consulta SQL otimizada em `RepositorioDeProjetosSQLAlchemy` (filtros, busca case-insensitive, ordenação determinística com desempate por `id`, paginação parametrizada e contadores sem N+1) | AC-2, AC-3, AC-4, AC-8 | 1, 2 | `uv run pytest tests/integration/test_projetos_repo.py -k "test_0045" -v` | done |
| 4 | Implementar endpoint `GET /v1/espacos/{espaco_id}/projetos` em FastAPI com validação rigorosa de schemas e paginação (rejeitando inválidos com 422) | AC-2, AC-3, AC-4, AC-8 | 3 | `uv run pytest tests/e2e/test_api_projetos.py -k "test_0045" -v` | done |
| 5 | Atualizar `web/src/features/espacos/navegacao.ts` habilitando `Todos os Projetos` em Espaço Trabalho com rota `/dashboard/espacos/[id]/projetos` | AC-1, AC-8 | — | `npm --prefix web run test -- src/features/espacos/navegacao.test.ts` | done |
| 6 | Implementar cliente de API e tipagens para listagem de projetos com envelope paginado e 3 contadores (`total_geral`, `total_filtrado`, `total_ativos`) | AC-2, AC-7, AC-8 | 4 | `npm --prefix web run test -- src/lib/api/neo-client.test.ts` | done |
| 7 | Implementar componentes de apresentação compacta (`ProjetoCardCompacto`, `ProjetoFiltros`, `ProjetoLista`, skeletons e empty states) com acessibilidade por teclado/leitores de tela e indicadores honestos | AC-4, AC-5, AC-6, AC-8 | 6 | `npm --prefix web run test -- src/features/projetos/components/projeto-lista-view.test.tsx` | done |
| 8 | Implementar a página `/dashboard/espacos/[id]/projetos/page.tsx` integrando cabeçalho com 3 contadores, reset de página ao filtrar e botões de ação rápida acessíveis | AC-1, AC-4, AC-5, AC-6, AC-7, AC-8 | 5, 7 | `npm --prefix web run test -- "src/app/dashboard/espacos/[id]/projetos/page.test.tsx"` | done |
| 9 | Executar bateria completa de Quality Gates (testes unitários, integração, E2E, cobertura > 90%, linter, typecheck e auditoria da esteira) | AC-1 a AC-8 | 8 | `uv run pytest tests/e2e/test_api_projetos.py tests/integration/test_projetos_repo.py tests/unit/domain/test_projetos.py tests/unit/application/test_listar_projetos.py --cov=src/neo/domain/projetos --cov=src/neo/application/projetos && npm --prefix web run test:coverage && npm --prefix web run build && uv run ruff check . && uv run mypy src && node scripts/audit-esteira.mjs` | done |

---

## Plano de teste
- **Unidade & Domínio (Backend):**
  - Definição clara de projeto ativo (`planejamento`, `em_andamento`, `pausado`).
  - Validação estrita de limites de paginação (`pagina >= 1`, `1 <= tamanho_pagina <= 100`).
  - Ordenação determinística com desempate secundário por `id`.
- **Infraestrutura & Repositório (SQLAlchemy):**
  - Consultas parametrizadas e prevenção de SQL Injection na busca textual (`busca`).
  - Ausência de consultas N+1 ao recuperar a lista de projetos e seus relacionamentos.
  - Testes de isolamento multi-tenant (verificando que projetos de outro espaço ou usuário nunca são retornados).
- **Interface API (FastAPI):**
  - Mapeamento estrito dos contratos de segurança (401, 403, 404 neutro, 409 primeiro acesso, 422 tipo de espaço inválido ou parâmetros fora dos limites).
  - Resposta paginada retornando `itens`, `total_geral`, `total_filtrado`, `total_ativos`, `pagina`, `tamanho_pagina` e `total_paginas`.
- **Frontend (Vitest / React Testing Library):**
  - Verificação de layout compacto, sem excesso de badges.
  - Indicadores operacionais e financeiros ausentes renderizando "—" com tooltip descritivo acessível.
  - Teste de foco por teclado (`Tab`) e atributos ARIA nos botões indisponíveis (`aria-disabled="true"`, `tabindex="0"`, `aria-describedby`).
  - Reset automático da paginação para a página 1 ao alterar filtros ou pesquisa.
  - Exibição diferenciada dos 3 contadores no cabeçalho da página.

---

## Divergências (SPEC_DEVIATION)
- [x] Nenhuma divergência identificada.

---

## Checklist de Definition of Done
- [x] Todos os critérios de aceite (AC-1 a AC-8) verificados por gates executáveis
- [x] Cobertura de código superior a 90% em backend (96%) e frontend (94%)
- [x] Qualidade estática 100% limpa (`ruff`, `mypy`, `oxlint`, `typecheck`)
- [x] Acessibilidade por teclado e leitores de tela validada
- [x] `docs/STATE.md` atualizado
