---
name: spec
description: Contrato da feature 0043 — reorganização da sidebar contextual dos Espaços com perfil no topo, remoção da marca NEO e da seção Espaços, e "Voltar ao Início" fixo no rodapé.
alwaysApply: true
---

# Spec — Refatoração da organização da sidebar contextual

> **Fonte da verdade.** Status: implementado (28/11/2026) · Tier: pequeno
> Termos conforme [docs/glossary.md](../../docs/glossary.md) e [domínio da 0040](../0040-criar-espaco/domain.md).
> Evolui pontualmente a estrutura da sidebar contextual definida em [0039](../0039-limpeza-template-painel/spec.md) (`AC-2`), [0040](../0040-criar-espaco/spec.md) (`AC-7`, `AC-10`, `AC-15`), [0041](../0041-navegacao-contextual-espaco/spec.md) (`AC-4`, `AC-5`, `AC-7`) e [0042](../0042-navegacao-espaco-trabalho/spec.md) (`AC-1`, `AC-7`).

## Resumo
A sidebar contextual exibida dentro de qualquer Espaço (`/dashboard/espacos/<id>`) passa a seguir uma organização limpa e fixa em quatro blocos: **1) Perfil do usuário** fixo no topo (no lugar da marca NEO), **2) Identificação do Espaço selecionado**, **3) Navegação contextual do Espaço** em área com rolagem independente e **4) Rodapé fixo** separado visualmente com a opção **"Voltar ao Início"**. A seção **"Espaços"** (título, listagem, troca rápida e botão **"Novo Espaço"**) é removida integralmente da sidebar, concentrando seleção e criação de Espaços no dashboard global (`/dashboard/overview`).

## Organização estrutural da sidebar (todos os tipos de Espaço)

| Ordem | Região | Comportamento de rolagem | Conteúdo |
|---|---|---|---|
| 1 | Topo (`SidebarHeader`) | Fixo | **Perfil do usuário** (`UserMenu`: avatar, nome e e-mail quando expandida; avatar com tooltip quando recolhida; dropdown com **"Minha conta"** → `/dashboard/profile` e **"Sair"**). Sem marca NEO. |
| 2 | Início de `SidebarContent` | Rola com a navegação | **Identificação do Espaço selecionado** (ícone, cor do tipo, nome truncado com `title` e rótulo do tipo). |
| 3 | Corpo de `SidebarContent` | Rolagem independente (`overflow-auto`) | **Navegação contextual do Espaço** (9 grupos expansíveis/diretos para **Trabalho**; **"Visão geral"** para **Estudos**, **Hobbies** e **Pessoal**). Sem seção "Espaços". |
| 4 | Rodapé (`SidebarFooter` + separador visual) | Fixo | Ação **"Voltar ao Início"** (link para `/dashboard/overview`, fecha drawer mobile ao navegar e oculta a sidebar ao chegar no dashboard global). Sem menu do usuário. |

## Critérios de aceite

### AC-1: Perfil do usuário fixo no topo e remoção da marca NEO na sidebar
- **Dado** um Usuário dentro de qualquer Espaço válido (`/dashboard/espacos/<id>`)
- **Quando** a sidebar é exibida
- **Então**:
  - o topo fixo (`SidebarHeader`) exibe o componente de **perfil do usuário** com avatar, nome e e-mail, abrindo o dropdown com exclusivamente **"Minha conta"** (leva a `/dashboard/profile`) e **"Sair"** (encerra a sessão);
  - a marca **NEO** não é exibida na sidebar (permanecendo apenas no cabeçalho global fora de Espaço, conforme 0041 AC-2);
  - o rodapé (`SidebarFooter`) não contém mais o menu do usuário;
  - no estado recolhido (`collapsible="icon"`), o perfil permanece funcional mostrando o avatar com tooltip e mantendo acesso ao dropdown

### AC-2: Opção "Voltar ao Início" fixada no rodapé com separação visual
- **Dado** um Usuário dentro de qualquer Espaço válido (`/dashboard/espacos/<id>`)
- **Quando** observa e aciona o rodapé da sidebar
- **Então**:
  - **"Voltar ao Início"** não aparece mais no topo/corpo da sidebar;
  - **"Voltar ao Início"** fica fixo no rodapé (`SidebarFooter`), visualmente separado da área de navegação (por separador/borda);
  - o item é um link para `/dashboard/overview` acessível por clique e teclado (com tooltip no modo recolhido); ao acioná-lo, fecha o drawer mobile (quando em mobile), navega para `/dashboard/overview` e torna a sidebar indisponível (0041 AC-5)

### AC-3: Remoção integral da seção Espaços da sidebar
- **Dado** um Usuário com um ou mais Espaços acessando qualquer `/dashboard/espacos/<id>`
- **Quando** a sidebar é renderizada
- **Então** não existem na sidebar o título **"Espaços"**, a listagem de Espaços do Usuário, atalhos de troca rápida entre Espaços nem o botão **"Novo Espaço"**;
- **e** a seleção de Espaços (links do cartão **Espaços**) e a criação de novos Espaços (botão `+` **"Novo Espaço"**) permanecem totalmente funcionais no dashboard global (`/dashboard/overview`)

### AC-4: Ordem dos blocos, rolagem independente e aplicação a todos os tipos de Espaço
- **Dado** um Espaço válido de qualquer tipo (`trabalho`, `estudos`, `hobbies` ou `pessoal`)
- **Quando** a sidebar é renderizada
- **Então**:
  - os elementos aparecem exatamente na ordem **1) Perfil do usuário** (`sidebar-header`, fixo) → **2) Identificação do Espaço selecionado** (`espaco-contexto`) → **3) Navegação contextual do Espaço** (`Navegação do Espaço`) → **4) "Voltar ao Início"** (`sidebar-footer`, fixo);
  - `SidebarContent` mantém rolagem independente (`min-h-0 flex-1 overflow-auto`) enquanto `SidebarHeader` e `SidebarFooter` permanecem fixos;
  - a navegação contextual de **Trabalho** (9 grupos, Home expandido, Dashboard ativo, selos `"Em breve"`) e dos demais tipos (`Visão geral`) permanece integralmente preservada

### AC-5: Estados desktop/mobile, acessibilidade, contratos atualizados e regressão zero
- **Dado** o painel em desktop (`≥ 768 px`) e mobile (`< 768 px`)
- **Quando** o Usuário recolhe/expandir a sidebar em desktop, abre/fecha o drawer em mobile ou navega pelo teclado
- **Então**:
  - recolher/expandir (`sidebar_state` + `SidebarToggle`) e drawer mobile funcionam normalmente com a nova organização;
  - foco visível, `aria-label`, `aria-current="page"`, `aria-expanded`, `aria-disabled="true"` e o link `"Pular para o conteúdo"` são preservados;
  - as specs anteriores (`0039`, `0040`, `0041`, `0042`) refletem pontualmente a remoção da marca NEO e da seção Espaços da sidebar e o reposicionamento do perfil e de "Voltar ao Início", sem regressões nas demais funcionalidades

## Matriz de decisão

| Situação / Tipo de Espaço | Topo fixo (`SidebarHeader`) | Corpo rolável (`SidebarContent`) | Seção "Espaços" / "Novo Espaço" | Rodapé fixo (`SidebarFooter`) | AC |
|---|---|---|---|---|---|
| Espaço `trabalho` válido (expandida) | Perfil (avatar, nome, e-mail + dropdown) | Contexto Trabalho + 9 grupos | Ausente | Separador + "Voltar ao Início" | AC-1 a AC-4 |
| Espaço `estudos`/`hobbies`/`pessoal` válido (expandida) | Perfil (avatar, nome, e-mail + dropdown) | Contexto do tipo + "Visão geral" | Ausente | Separador + "Voltar ao Início" | AC-1 a AC-4 |
| Qualquer Espaço válido (desktop recolhida) | Avatar do perfil + dropdown + tooltip | Ícone do contexto + ícones da navegação | Ausente | Separador + ícone "Voltar ao Início" + tooltip | AC-1, AC-2, AC-5 |
| Qualquer Espaço válido (mobile drawer) | Perfil completo no topo do drawer | Contexto + navegação rolável | Ausente | Separador + "Voltar ao Início" (fecha drawer) | AC-2, AC-5 |
| Dashboard global (`/dashboard/overview`) | Sem sidebar (marca NEO e `UserMenu` no cabeçalho global) | Cartão **Espaços** (links + botão `+` "Novo Espaço") | No cartão da home | — | AC-3, AC-5 |

## Casos de borda e erros
- **Abertura do dropdown do perfil no topo da sidebar:** alinhamento `align="start"` para abrir para baixo sem cortar no topo da viewport (tanto expandida quanto recolhida).
- **Muitos grupos expandidos em Espaço Trabalho:** os 7 grupos expansíveis abertos simultaneamente rolam apenas dentro de `SidebarContent`, mantendo o perfil no topo e **"Voltar ao Início"** no rodapé sempre visíveis.
- **Mobile (`< 768 px`):** clicar em **"Voltar ao Início"** no rodapé ou em **"Minha conta"** no perfil fecha/navega sem deixar o drawer preso.
- **Usuário com nome ou e-mail longo:** truncado com reticências no topo da sidebar sem quebrar a largura do container nem empurrar o ícone de dropdown para fora.
- **Espaço inexistente/de terceiro ou validação pendente:** mantém a sidebar indisponível conforme 0041 (nenhuma mudança).

## Fora de escopo
> Vinculante. Não implemente nada aqui.
- Redesign do dashboard global ou do dashboard do Espaço.
- Alterações na API FastAPI, banco de dados, CLI ou regras de negócio de Espaços.
- Exclusão ou edição de Espaços existentes.
- Alterações nos 9 grupos/itens de navegação contextual de Trabalho ou na navegação dos demais tipos.
- Alterações no cabeçalho global (`/dashboard/overview` e `/dashboard/profile`).

## Rastreabilidade e contratos
- **Contratos preservados integralmente:** [0036 — Login](../0036-login-painel-web/spec.md), [0037 — API e primeiro acesso](../0037-api-fundacao-primeiro-acesso/spec.md), [0038 — Página inicial](../0038-home-painel/spec.md), [0039 — Painel só com o Neo](../0039-limpeza-template-painel/spec.md) (`AC-1`, `AC-3` a `AC-7`), [0040 — Criar Espaço](../0040-criar-espaco/spec.md) (`AC-1` a `AC-6`, `AC-8`, `AC-9`, `AC-11` a `AC-14`), [0041 — Navegação contextual](../0041-navegacao-contextual-espaco/spec.md) (`AC-1` a `AC-3`, `AC-6`) e [0042 — Espaço Trabalho](../0042-navegacao-espaco-trabalho/spec.md) (`AC-2` a `AC-6`, `AC-8`).
- **Contratos atualizados pontualmente por esta feature:**
  - `0039` (`AC-2`): marca NEO removida da sidebar; perfil do usuário movido do rodapé para o topo.
  - `0040` (`AC-7`, `AC-10`, `AC-15`): seção "Espaços" e item "Novo Espaço" removidos da sidebar (`AC-15` revogado); criação ocorre pelo `+` da página inicial.
  - `0041` (`AC-4`, `AC-5`, `AC-7`): nova organização da sidebar (perfil no topo, sem marca NEO nem seção Espaços, "Voltar ao Início" fixo no rodapé).
  - `0042` (`AC-1`, `AC-7`): criação de Trabalho pelo `+` da página inicial; sidebar de Trabalho segue a nova organização sem seção Espaços.
- **ADRs relacionados:** [ADR-0010](../../docs/architecture/adr/0010-painel-web-nextjs-com-clerk.md)
