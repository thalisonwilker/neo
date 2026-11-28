---
name: spec
description: Contrato da feature 0042 — jornada de criação e navegação contextual do Espaço Trabalho com sidebar extensível de 9 grupos, itens "Em breve" e preservação dos contratos 0040 e 0041.
alwaysApply: true
---

# Spec — Jornada de criação e navegação — Espaço Trabalho

> **Fonte da verdade.** Status: implementado (28/11/2026) · Tier: pequeno
> Termos conforme [docs/glossary.md](../../docs/glossary.md) e [domínio da 0040](../0040-criar-espaco/domain.md).
> Evolui pontualmente a navegação interna da sidebar da [0041](../0041-navegacao-contextual-espaco/spec.md) (AC-4) para o tipo **Trabalho**, estruturando um catálogo de navegação extensível por `TipoEspaco` e preservando integralmente os contratos das features 0036–0041 (inclusive `agentes_sugeridos` como preferência persistida, sem novas tabelas/API nesta etapa).

## Resumo
Ao criar ou acessar um **Espaço** do tipo **Trabalho** (`/dashboard/espacos/<id>`), o Usuário passa a ver na sidebar contextual uma navegação profissional organizada em **9 grupos** na ordem definida (7 grupos expansíveis com subitens e 2 itens diretos), com ícones semânticos, destaque da rota ativa (**Home → Dashboard**) e identificação **"Em breve"** (não navegável, sem erros/404) para funcionalidades ainda não implementadas. Os demais tipos de Espaço (`estudos`, `hobbies`, `pessoal`), a criação com meta semanal e preferência `agentes_sugeridos`, o dashboard inicial vazio de Trabalho e todas as regras de disponibilidade/estado da sidebar da 0041 são integralmente preservados.

## Catálogo de navegação — Espaço Trabalho

Ordem obrigatória dos 9 grupos exibidos **exclusivamente** quando o Espaço aberto tem `tipo === "trabalho"`:

| # | Grupo | Tipo na sidebar | Estado inicial | Itens (na ordem) | Navegável agora |
|---|---|---|---|---|---|
| 1 | **Home** | Grupo expansível | **Expandido** (contém a rota ativa) | **Dashboard**, Tarefas, Prazos, Épicos, Reuniões | Apenas **Dashboard** (`/dashboard/espacos/<id>`); demais: `Em breve` |
| 2 | **Projetos** | Grupo expansível | Recolhido (abre automaticamente em rota ativa de Projeto) | Todos os Projetos, **Criar novo Projeto**, Configurações | Apenas **Criar novo Projeto** (`/dashboard/espacos/<id>/projetos/novo`, [0044](../0044-criar-projeto/spec.md)); demais: `Em breve` |
| 3 | **Entregas** | Grupo expansível | Recolhido | Dashboard, Roadmap, Git, Deploys, Configurações | Todos: `Em breve` |
| 4 | **Clientes** | Grupo expansível | Recolhido | Dashboard, Clientes, Cadastrar, Configurações | Todos: `Em breve` |
| 5 | **Orçamentos** | Grupo expansível | Recolhido | Dashboard, Saldo, Receitas, Despesas, Configurações | Todos: `Em breve` |
| 6 | **Agentes & Skills** | Grupo expansível | Recolhido | Agentes, Skills, Workflows, Automações, Configurações | Todos: `Em breve` |
| 7 | **Insights** | Grupo expansível | Recolhido | Analytics, Relatórios | Todos: `Em breve` |
| 8 | **Integrações** | Item direto | — | — | `Em breve` |
| 9 | **Configurações** | Item direto | — | — | `Em breve` |

## Critérios de aceite

### AC-1: Criação de Espaço Trabalho com validação, persistência e redirecionamento
- **Dado** o modal **"Criar Espaço"** aberto a partir da página inicial (`+`) *(item da sidebar removido pela [0043](../0043-organizacao-sidebar-contextual/spec.md))* com o tipo **Trabalho** selecionado
- **Quando** o Usuário informa nome obrigatório (1 a 100 caracteres), meta semanal válida (1 a 168 horas, sugerida em 30h) e escolhe ligar ou desligar a opção de carregar agentes e skills sugeridos (`agentes_sugeridos`), e confirma
- **Então** o painel valida os campos obrigatórios (impedindo envio inválido), persiste `nome`, `tipo: "trabalho"`, `meta_semanal` e `agentes_sugeridos` via `POST /v1/espacos`, redireciona para `/dashboard/espacos/<novo-id>` e, confirmada a autorização do Espaço na conta, exibe o dashboard de Trabalho com a sidebar contextual de Trabalho

### AC-2: Estrutura, ordem, ícones e contexto do Espaço Trabalho na sidebar
- **Dado** um Usuário acessando um Espaço válido do tipo **Trabalho** em `/dashboard/espacos/<id>`
- **Quando** a sidebar contextual carrega
- **Então**:
  - a sidebar **não** repete bloco de contexto do Espaço nem exibe a marca NEO;
  - a área de navegação do Espaço apresenta exatamente os **9 grupos** na ordem da tabela acima (**Home**, **Projetos**, **Entregas**, **Clientes**, **Orçamentos**, **Agentes & Skills**, **Insights**, **Integrações**, **Configurações**), com ícones semânticos em cada grupo e item e todos os subitens na ordem estabelecida

### AC-3: Expansão e recolhimento independente dos grupos
- **Dado** a sidebar de um Espaço do tipo **Trabalho** aberta
- **Quando** ela carrega inicialmente
- **Então** apenas o grupo **Home** (que contém a rota ativa) inicia **expandido** (`aria-expanded="true"`), e os outros 6 grupos expansíveis (**Projetos**, **Entregas**, **Clientes**, **Orçamentos**, **Agentes & Skills**, **Insights**) iniciam **recolhidos** (`aria-expanded="false"`);
- **e quando** o Usuário clica ou aciona por teclado (Enter/Espaço) o gatilho de qualquer grupo expansível, o grupo alterna entre expandido e recolhido de forma independente (sem fechar outros grupos já abertos)

### AC-4: Destaque da rota ativa e tratamento de itens "Em breve"
- **Dado** um Usuário em `/dashboard/espacos/<id>` de um Espaço do tipo **Trabalho**
- **Quando** observa e interage com os itens da sidebar
- **Então**:
  - **Home → Dashboard** (`/dashboard/espacos/<id>`) e **Projetos → Criar novo Projeto** (`/dashboard/espacos/<id>/projetos/novo`, [0044](../0044-criar-projeto/spec.md)) são links navegáveis, destacados como página ativa (`aria-current="page"`) quando visitados;
  - todos os demais subitens dos grupos 1–7 e os itens diretos **Integrações** e **Configurações** exibem o indicador visual **"Em breve"**, possuem `aria-disabled="true"` e **não navegam nem geram erro/404** ao clicar ou ativar via teclado, mantendo o Usuário na rota atual

### AC-5: Dashboard inicial contextual de Trabalho com estados vazios reais
- **Dado** um Espaço do tipo **Trabalho** recém-criado ou sem dados operacionais, com meta semanal `M`
- **Quando** o Usuário abre `/dashboard/espacos/<id>`
- **Então** vê o dashboard de Trabalho na cor `#00FFB2` com:
  - 4 indicadores: **Tarefas abertas** (`0` · `0 concluídas`), **Horas na semana** (`0h` · `meta de <M>h`), **Projetos ativos** (`0` · `nenhum ainda`) e **Deploys no mês** (`0` · `neste mês`);
  - 6 cartões com estados vazios reais (sem dados fictícios): **Em andamento e para hoje**, **Horas por dia** (gráfico semanal zerado), **Projetos**, **Agenda**, **Sugestões do NEO** e **Hábitos**

### AC-6: Recarga, isolamento entre Espaços e preservação dos demais tipos
- **Dado** um Usuário com múltiplos Espaços (por exemplo, dois Espaços **Trabalho** e um Espaço **Estudos**, **Hobbies** ou **Pessoal**)
- **Quando**:
  - recarrega (F5) `/dashboard/espacos/<id>` de um Espaço **Trabalho** → a sidebar de Trabalho, os 9 grupos e o destaque em **Home → Dashboard** são preservados de forma consistente;
  - alterna de um Espaço **Trabalho A** para um Espaço **Trabalho B** → o contexto (nome, meta semanal, link de **Home → Dashboard** para `/dashboard/espacos/<id-B>`) é atualizado exclusivamente com os dados do Espaço B, garantindo isolamento entre Espaços;
  - abre um Espaço do tipo **Estudos**, **Hobbies** ou **Pessoal** → exibe **apenas** a navegação padrão desse tipo (**Visão geral**), sem exibir nenhum dos 9 grupos exclusivos de Trabalho;
  - acessa um ID inexistente/de terceiro ou enquanto a validação/autorização está pendente → mantém a sidebar **indisponível** conforme a 0041

### AC-7: Controles da sidebar, retorno ao Início e menu do usuário
- **Dado** um Usuário dentro de um Espaço **Trabalho**
- **Quando** interage com os controles estruturais da sidebar
- **Então**:
  - recolher e expandir a sidebar em desktop (`SidebarToggle` / cookie `sidebar_state`) e abrir/fechar o drawer em mobile funcionam sem quebra visual;
  - a opção **"Voltar ao Início"** no rodapé da sidebar leva para `/dashboard/overview` e torna a sidebar indisponível (`0041 AC-5`);
  - o menu do usuário (**"Minha conta"** e **"Sair"**) permanece no topo da sidebar (`0043 AC-1`) e fecha o drawer mobile ao navegar *(troca rápida e "Novo Espaço" na sidebar removidos pela [0043](../0043-organizacao-sidebar-contextual/spec.md))*

### AC-8: Extensibilidade, Design System, acessibilidade e regressão zero
- **Dado** a implementação da navegação por tipo de Espaço
- **Quando** inspecionada e executada em testes e build
- **Então**:
  - a definição dos grupos e itens é centralizada e extensível por `TipoEspaco` (permitindo plugar os demais tipos em features futuras sem reescrever `AppSidebar`);
  - reutiliza os componentes existentes do Design System (`Collapsible`, `SidebarMenuSub`, `Badge`, `Icons`, `PERFIS_DE_TIPO`, tema único NEO escuro);
  - mantém acessibilidade (teclado, foco visível, `aria-expanded`, `aria-current="page"`, `aria-disabled="true"`), responsividade sem rolagem horizontal e **zero regressões** nos testes e contratos das features 0036–0041

## Matriz de decisão

| Tipo do Espaço / Situação | Sidebar disponível | Navegação exibida na sidebar | Grupos inicialmente expandidos | Item ativo | Itens "Em breve" | AC |
|---|---|---|---|---|---|---|
| `trabalho` (Espaço válido e autorizado) | Sim | 9 grupos de Trabalho na ordem definida | Apenas **Home** | **Home → Dashboard** (`/dashboard/espacos/<id>`) | Selo `"Em breve"`, `aria-disabled="true"`, não navegam | AC-2, AC-3, AC-4, AC-6 |
| `estudos` / `hobbies` / `pessoal` (Espaço válido) | Sim | Padrão da 0041 (**Visão geral**) | — | **Visão geral** (`/dashboard/espacos/<id>`) | Nenhum | AC-6 |
| Clique/teclado em item `"Em breve"` | Sim | Mantém a mesma navegação | Sem alteração | Mantém **Home → Dashboard** | Não altera URL, não gera 404/erro | AC-4 |
| Recarga (F5) em `/dashboard/espacos/<id>` (`trabalho`) | Sim (após validação) | 9 grupos de Trabalho | Apenas **Home** | **Home → Dashboard** | Mesmo comportamento | AC-6 |
| Clique em **"Voltar ao Início"** | Não (em `/dashboard/overview`) | — (cabeçalho global) | — | — | — | AC-7 |
| Validação pendente ou Espaço inexistente/de terceiro | Não | — | — | — | — | AC-6 |

## Casos de borda e erros
- **Sidebar recolhida em desktop (rail de ícones `collapsible='icon'`):** os grupos e itens de Trabalho não quebram o layout do rail nem exibem texto vazando; ao expandir novamente, os grupos mantêm seus rótulos e estado de expansão.
- **Múltiplos Espaços do tipo Trabalho na mesma conta:** o link de **Home → Dashboard** sempre aponta para o `id` do Espaço atualmente aberto (`/dashboard/espacos/<id>`), nunca para o anterior.
- **Troca de Trabalho → Estudos → Trabalho:** ao entrar em Estudos, nenhum grupo de Trabalho permanece montado; ao voltar para Trabalho, os 9 grupos reaparecem com **Home** expandido.
- **Cliques repetidos ou ativação por teclado em item `"Em breve"`:** nenhuma chamada de rede, mudança de rota ou fechamento indesejado do estado da página ocorre.
- **Preferência `agentes_sugeridos: true` vs `false` na criação:** o valor escolhido pelo Usuário continua sendo enviado e persistido exatamente como informado em `POST /v1/espacos` (0040 AC-1/AC-2); o provisionamento efetivo de registros de agentes/skills permanece fora do escopo desta feature e deverá ser idempotente quando o módulo de Agentes & Skills for implementado.

## Fora de escopo
> Vinculante. Não implemente nada aqui.
- Implementação das telas/módulos de Tarefas, Prazos, Épicos, Reuniões, Projetos, Entregas, Clientes, Orçamentos, Agentes & Skills, Insights, Integrações e Configurações.
- Criação de tabelas, migrations ou endpoints novos na API para provisionar agentes/skills/workflows concretos (a flag `agentes_sugeridos` já persistida na 0040 é preservada; a execução/provisionamento efetivo entra na feature dedicada de Agentes & Skills).
- Integrações externas (Git, deploys, calendário externo) e regras de negócio financeiras.
- Alterações na navegação ou dashboard dos tipos **Estudos**, **Hobbies** e **Pessoal**.
- Redesign do dashboard inicial de Trabalho já entregue na 0040.

## Rastreabilidade e contratos
- **Contratos preservados integralmente:** [0036 — Login](../0036-login-painel-web/spec.md), [0037 — API e primeiro acesso](../0037-api-fundacao-primeiro-acesso/spec.md), [0038 — Página inicial](../0038-home-painel/spec.md), [0039 — Painel só com o Neo](../0039-limpeza-template-painel/spec.md), [0040 — Criar Espaço](../0040-criar-espaco/spec.md) (`AC-1` a `AC-15`) e [0041 — Navegação contextual por Espaço](../0041-navegacao-contextual-espaco/spec.md) (`AC-1` a `AC-3`, `AC-5` a `AC-7`).
- **Contrato evoluído pontualmente por esta feature:** `0041` (`AC-4`: a seção `Navegação do Espaço` passa a usar o catálogo extensível por `TipoEspaco`, exibindo os 9 grupos para `trabalho` e mantendo **"Visão geral"** para `estudos`, `hobbies` e `pessoal`, além de exibir o rótulo do tipo junto ao nome/ícone no contexto do Espaço).
- **ADRs relacionados:** [ADR-0010](../../docs/architecture/adr/0010-painel-web-nextjs-com-clerk.md)
