---
name: tasks
description: Decomposição e gates da feature 0041 (navegação contextual por Espaço).
alwaysApply: false
---

# Tasks — Navegação contextual por Espaço

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e tem um gate executável.
> Todos os comandos do painel rodam dentro de `web/`.
> Sem ferramenta de gestão (Jira/Linear) conectada nesta sessão: a coluna de issue não se aplica (pode ser adicionada rodando `/integracoes`).

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Regra pura de disponibilidade da sidebar (`web/src/components/layout/shell-mode.ts`): resolver a matriz de decisão (rota + contexto de Usuário pendente/resolvido + `espacos` da conta → `indisponivel` vs `disponivel` com o `EspacoDTO` autorizado), garantindo tratamento idêntico para Espaço inexistente ou de terceiro e indisponibilidade enquanto pendente | AC-1, AC-2, AC-4, AC-5, AC-6 | — | `cd web && npx vitest run src/components/layout/shell-mode.test.ts` | done |
| 2 | Shell condicional do dashboard e cabeçalho global com menu do usuário: extrair menu do usuário reutilizável (`Minha conta` e `Sair`), criar `DashboardShell` consumindo `shell-mode.ts` em `web/src/app/dashboard/layout.tsx` (preservando `auth.protect()` e `NeoAccessGuard`), separando disponibilidade da sidebar do seu estado (`expandida`/`recolhida` via `sidebar_state` em desktop e `fechada`/drawer em mobile) e exibindo cabeçalho global com marca **NEO**, trilha neutra e menu do usuário sempre que a sidebar estiver indisponível | AC-1, AC-2, AC-5, AC-6 | 1 | `cd web && npx vitest run src/app/dashboard/layout.test.tsx src/components/layout/painel-neo.test.tsx` | done |
| 3 | Sidebar contextual do Espaço (`web/src/components/layout/app-sidebar.tsx`): exibir contexto do Espaço selecionado (ícone, cor e nome) com item ativo "Visão geral", ação explícita "Voltar ao Início", grupo de troca rápida "Espaços" + "Novo Espaço" (redirecionando para o novo Espaço ao criar) e rodapé do usuário, preservando estados expandido/recolhido em desktop e fechamento do drawer mobile ao navegar | AC-4, AC-5, AC-6, AC-7 | 2 | `cd web && npx vitest run src/components/layout/painel-neo.test.tsx` | done |
| 4 | Cartão **Espaços** clicável no dashboard global (`web/src/features/home/components/home-view.tsx`) `[P]`: transformar cada Espaço listado em `<Link>` para `/dashboard/espacos/<id>` acessível por clique e teclado, preservando saudação, contadores, calendário, botão `+` ("Novo Espaço" redirecionando ao novo Espaço) e Próximas tarefas | AC-1, AC-3, AC-7 | — | `cd web && npx vitest run src/features/home/components/home-view.test.tsx` | done |
| 5 | Verificação ponta a ponta do painel, gates finais e documentação viva: confirmar ausência de regressões nos contratos preservados (0036–0040), validar redirecionamento pós-criação por ambos os pontos de entrada, responsividade/acessibilidade, atualizar `docs/STATE.md` e status da spec, e executar toda a bateria do painel + auditoria da esteira | AC-1 a AC-7 | 2, 3, 4 | `(cd web && npm run typecheck && npx oxlint && npx oxfmt --check src vitest.config.mts vitest.setup.ts && npm run test && npx next build) && node scripts/audit-esteira.mjs .` | done |

> Uma task só vira `done` quando o **gate passa** (comandos em `docs/engineering/TESTING.md`) — não por inspeção visual. Um commit por task.

## Contratos de outras specs citados na spec
> Não são critérios desta feature; são contratos preservados ou evoluídos, cobertos pelo gate de regressão.

- [0040](../0040-criar-espaco/spec.md): AC-11, AC-12, AC-14, AC-15 — task 5.

## Plano de teste
- **Unidade (`web/src/components/layout/shell-mode.test.ts`):** todas as linhas da matriz de decisão — validação pendente (`usuario` indefinido), `/dashboard/overview`, `/dashboard/profile` (e subrotas), `/dashboard/espacos/<id-válido>`, `/dashboard/espacos/<id-inexistente>` e `/dashboard/espacos/<id-de-terceiro>` (verificando retorno idêntico e ausência de exposição de dados).
- **Componentes e integração do shell (`web/src/components/layout/painel-neo.test.tsx` e `web/src/app/dashboard/layout.test.tsx`):** sidebar indisponível durante validação pendente e nas rotas globais (mesmo com `defaultOpen=true`), tratamento idêntico para Espaço inexistente/de terceiro (trilha `"Espaço"`, sem sidebar, sem dados de terceiros), disponibilidade da sidebar apenas em Espaço válido respeitando estado expandido/recolhido em desktop e fechado/drawer em mobile, retorno ao Início tornando a sidebar indisponível e redirecionamento para `/dashboard/espacos/<novo-id>` após criação tanto pela home quanto pela sidebar.
- **Página inicial (`web/src/features/home/components/home-view.test.tsx`):** links clicáveis de Espaços apontando para `/dashboard/espacos/<id>`, criação de Espaço via `+` preservada e regressão zero da 0038/0040.
- **Build e análise estática:** `npm run typecheck`, `npx oxlint`, `npx oxfmt --check`, `npm run test` (suíte completa do painel) e `npx next build`.

## Divergências (SPEC_DEVIATION)
- Nenhuma divergência identificada.

## Checklist de Definition of Done
- [x] Todos os AC verdes **pelo gate executável** (não por inspeção)
- [x] Análise estática limpa (`typecheck`, `oxlint`, `oxfmt --check`, `next build`)
- [x] Nenhum `SPEC_DEVIATION` pendente
- [x] Spec reflete o que foi construído (status atualizado para `implementado`)
- [x] `docs/STATE.md` atualizado (próximo passo / decisões)
