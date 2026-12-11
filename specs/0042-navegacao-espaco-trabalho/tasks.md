---
name: tasks
description: Decomposição e gates da feature 0042 (jornada de criação e navegação do Espaço Trabalho).
alwaysApply: false
---

# Tasks — Jornada de criação e navegação — Espaço Trabalho

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e tem um gate executável.
> Todos os comandos do painel rodam dentro de `web/`.
> Sem ferramenta de gestão (Jira/Linear) conectada nesta sessão: a coluna de issue não se aplica (pode ser adicionada rodando `/integracoes`).

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Catálogo extensível de navegação por `TipoEspaco` (`web/src/features/espacos/navegacao.ts`): modelar grupos expansíveis, subitens e itens diretos por tipo de Espaço com ícones semânticos, selo `emBreve` e regra de grupo inicialmente expandido — definindo os 9 grupos exatos do tipo **Trabalho** e preservando **"Visão geral"** para `estudos`, `hobbies` e `pessoal` — com testes unitários | AC-2, AC-3, AC-4, AC-6, AC-8 | — | `cd web && npx vitest run src/features/espacos/navegacao.test.ts` | done |
| 2 | Sidebar contextual do Espaço Trabalho (`web/src/components/layout/app-sidebar.tsx` + ícones necessários em `web/src/components/icons.tsx`): exibir nome, ícone e tipo no contexto do Espaço; renderizar os 9 grupos expansíveis/diretos via `Collapsible`, `SidebarMenuSub` e `Badge` (`"Em breve"`, `aria-disabled="true"`, sem navegação), iniciar apenas **Home** expandido com **Dashboard** ativo (`aria-current="page"`), preservar comportamento dos demais tipos, troca de Espaços, "Voltar ao Início", `UserMenu`, rail recolhido e drawer mobile | AC-2, AC-3, AC-4, AC-6, AC-7, AC-8 | 1 | `cd web && npx vitest run src/components/layout/painel-neo.test.tsx src/components/layout/navegacao-trabalho.test.tsx src/features/espacos/components/espaco-dashboard.test.tsx` | done |
| 3 | Cobertura integrada da jornada de Trabalho (`AC-1, AC-5, AC-6, AC-7`): garantir testes cobrindo criação de Espaço Trabalho (validação, meta semanal, `agentes_sugeridos`, redirecionamento para `/dashboard/espacos/<id>`), dashboard inicial vazio de Trabalho junto à sidebar contextual, recarga de página, isolamento ao alternar entre dois Espaços Trabalho e entre Trabalho e outros tipos, e retorno ao Início sem sidebar | AC-1, AC-5, AC-6, AC-7 | 2 | `cd web && npx vitest run src/components/layout/navegacao-trabalho.test.tsx src/features/espacos/components/criar-espaco-modal.test.tsx src/features/espacos/components/espaco-dashboard.test.tsx` | done |
| 4 | Gates finais, auditoria SDD e documentação viva: rodar `typecheck`, `oxlint`, `oxfmt --check`, suíte completa Vitest, `npx next build` e `node scripts/audit-esteira.mjs .`; atualizar status da spec para `implementado`, marcar DoD e atualizar `docs/STATE.md` | AC-1 a AC-8 | 1, 2, 3 | `(cd web && npm run typecheck && npx oxlint && npx oxfmt --check src vitest.config.mts vitest.setup.ts && npm run test && npx next build) && node scripts/audit-esteira.mjs .` | done |

> Uma task só vira `done` quando o **gate passa** (comandos em `docs/engineering/TESTING.md`) — não por inspeção visual. Um commit por task.

## Contratos de outras specs citados na spec
> Não são critérios desta feature; são contratos preservados ou evoluídos, cobertos pelo gate de regressão.

- [0040](../0040-criar-espaco/spec.md): AC-15 — task 4.

## Plano de teste
- **Unidade (`web/src/features/espacos/navegacao.test.ts`):** ordem exata dos 9 grupos e todos os subitens de `trabalho`, apenas **Home** com `expandidoPorPadrao: true`, apenas **Home → Dashboard** navegável com href `/dashboard/espacos/<id>`, todos os demais com `emBreve: true` e sem href, e retorno da navegação padrão (`Visão geral`) para `estudos`, `hobbies` e `pessoal`.
- **Componentes e integração (`web/src/components/layout/navegacao-trabalho.test.tsx` e `painel-neo.test.tsx`):** renderização do contexto do Espaço (ícone, cor, nome e tipo), 9 grupos na ordem exata, expansão/recolhimento independente por clique e teclado (`aria-expanded`), **Home → Dashboard** com `aria-current="page"`, itens `"Em breve"` com selo e `aria-disabled="true"` sem navegar, isolamento ao alternar entre Espaços Trabalho A/B e Trabalho/Estudos, recarga consistente, preservação dos demais tipos, controles desktop/mobile e retorno ao Início ocultando a sidebar.
- **Jornada de criação e dashboard (`criar-espaco-modal.test.tsx` e `espaco-dashboard.test.tsx`):** criação de Trabalho com validação, meta semanal e `agentes_sugeridos`, redirecionamento para `/dashboard/espacos/<id>` e dashboard vazio com os 4 indicadores e 6 cartões de Trabalho.
- **Build e análise estática:** `npm run typecheck`, `npx oxlint`, `npx oxfmt --check`, `npm run test` (suíte completa do painel) e `npx next build`.

## Divergências (SPEC_DEVIATION)
- Nenhuma divergência identificada.

## Checklist de Definition of Done
- [x] Todos os AC verdes **pelo gate executável** (não por inspeção)
- [x] Análise estática limpa (`typecheck`, `oxlint`, `oxfmt --check`, `next build`)
- [x] Nenhum `SPEC_DEVIATION` pendente
- [x] Spec reflete o que foi construído (status atualizado para `implementado`)
- [x] `docs/STATE.md` atualizado (próximo passo / decisões)
