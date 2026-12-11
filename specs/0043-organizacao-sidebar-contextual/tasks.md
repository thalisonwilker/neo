---
name: tasks
description: Decomposição e gates da feature 0043 (refatoração da organização da sidebar contextual).
alwaysApply: false
---

# Tasks — Refatoração da organização da sidebar contextual

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e tem um gate executável.
> Todos os comandos do painel rodam dentro de `web/`.
> Sem ferramenta de gestão (Jira/Linear) conectada nesta sessão: a coluna de issue não se aplica (pode ser adicionada rodando `/integracoes`).

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Reorganizar `AppSidebar` e adaptar `UserMenu` no topo (`web/src/components/layout/app-sidebar.tsx` e `web/src/components/layout/user-menu.tsx`): mover `UserMenu` para `SidebarHeader` (com `align="start"`, tooltip no modo recolhido e ocultação do chevron no rail), remover `MarcaNeo` e `GrupoEspacos` integralmente, manter contexto do Espaço + `Navegação do Espaço` em `SidebarContent` rolável e fixar **"Voltar ao Início"** em `SidebarFooter` com separação visual | AC-1, AC-2, AC-3, AC-4, AC-5 | — | `cd web && npx vitest run src/components/layout/painel-neo.test.tsx src/components/layout/navegacao-trabalho.test.tsx` | done |
| 2 | Atualizar suítes de testes e contratos das specs anteriores (`painel-neo.test.tsx`, `navegacao-trabalho.test.tsx`, `espaco-dashboard.test.tsx`, `criar-espaco-modal.test.tsx` e atualizações pontuais em `specs/0039`, `0040`, `0041`, `0042`): validar ordem exata dos 4 blocos para todos os tipos de Espaço, ausência da marca NEO e da seção Espaços na sidebar, perfil no topo (desktop expandido/recolhido e mobile), "Voltar ao Início" no rodapé e criação/seleção pelo dashboard global | AC-1, AC-2, AC-3, AC-4, AC-5 | 1 | `cd web && npx vitest run src/components/layout/painel-neo.test.tsx src/components/layout/navegacao-trabalho.test.tsx src/features/espacos/components/espaco-dashboard.test.tsx src/features/espacos/components/criar-espaco-modal.test.tsx src/features/home/components/home-view.test.tsx` | done |
| 3 | Gates finais, auditoria SDD e documentação viva: executar `typecheck`, `oxlint`, `oxfmt --check`, suíte completa Vitest, `npx next build` e `node scripts/audit-esteira.mjs .`; atualizar status da spec para `implementado`, marcar DoD e atualizar `docs/STATE.md` | AC-1 a AC-5 | 1, 2 | `(cd web && npm run typecheck && npx oxlint && npx oxfmt --check src vitest.config.mts vitest.setup.ts && npm run test && npx next build) && node scripts/audit-esteira.mjs .` | done |

> Uma task só vira `done` quando o **gate passa** (comandos em `docs/engineering/TESTING.md`) — não por inspeção visual. Um commit por task.

## Contratos de outras specs citados na spec
> Não são critérios desta feature; são contratos preservados ou evoluídos, cobertos pelo gate de regressão.

- [0040](../0040-criar-espaco/spec.md): AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-14, AC-15 — tasks 2 e 3.

## Plano de teste
- **Estrutura e ordem da sidebar (`painel-neo.test.tsx` e `navegacao-trabalho.test.tsx`):** verificar perfil (`UserMenu`, avatar/nome/e-mail, `"Minha conta"` e `"Sair"`) exclusivamente dentro de `[data-slot="sidebar-header"]`, ausência da marca `"NEO — Início"` na sidebar, ausência do grupo `"Espaços"` e do botão `"Novo Espaço"` na sidebar, presença de `[data-slot="espaco-contexto"]` e `Navegação do Espaço` dentro de `[data-slot="sidebar-content"]` para todos os 4 tipos (`trabalho`, `estudos`, `hobbies`, `pessoal`), e `"Voltar ao Início"` exclusivamente dentro de `[data-slot="sidebar-footer"]` com separador visual.
- **Estados desktop/mobile e retorno ao Início:** recolher/expandir sidebar, drawer mobile fechando ao clicar em `"Voltar ao Início"`, e sidebar tornando-se indisponível ao voltar para `/dashboard/overview`.
- **Dashboard global (`home-view.test.tsx` e `criar-espaco-modal.test.tsx`):** seleção de Espaços por link e criação via botão `+` preservadas integralmente.
- **Build e análise estática:** `npm run typecheck`, `npx oxlint`, `npx oxfmt --check`, `npm run test` (suíte completa) e `npx next build`.

## Divergências (SPEC_DEVIATION)
- Nenhuma divergência identificada.

## Checklist de Definition of Done
- [x] Todos os AC verdes **pelo gate executável** (não por inspeção)
- [x] Análise estática limpa (`typecheck`, `oxlint`, `oxfmt --check`, `next build`)
- [x] Nenhum `SPEC_DEVIATION` pendente
- [x] Spec reflete o que foi construído (status atualizado para `implementado`)
- [x] Contratos anteriores (`0039`, `0040`, `0041`, `0042`) atualizados pontualmente
- [x] `docs/STATE.md` atualizado (próximo passo / decisões)
