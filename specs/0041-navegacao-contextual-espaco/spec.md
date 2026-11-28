---
name: spec
description: Contrato da feature 0041 — dashboard global sem sidebar em largura total e sidebar contextual exibida apenas dentro de um Espaço válido e autorizado.
alwaysApply: true
---

# Spec — Navegação contextual por Espaço

> **Fonte da verdade.** Status: implementado (28/11/2026) · Tier: pequeno
> Termos conforme [docs/glossary.md](../../docs/glossary.md) e [domínio da 0040](../0040-criar-espaco/domain.md).
> Evolui pontualmente os contratos de cabeçalho e menu lateral das specs [0039](../0039-limpeza-template-painel/spec.md) (AC-2, AC-4) e [0040](../0040-criar-espaco/spec.md) (AC-15), preservando integralmente a arquitetura, o Design System e todos os demais contratos anteriores.

## Resumo
O dashboard global (`/dashboard/overview`) passa a exibir o conteúdo em largura total, com a sidebar indisponível, mantendo todos os elementos da página inicial e permitindo acessar qualquer Espaço diretamente pelo cartão **Espaços** (ou criar um novo). A sidebar passa a ficar disponível exclusivamente dentro de um Espaço válido e pertencente ao Usuário (`/dashboard/espacos/<id>`), apresentando o contexto e a navegação daquele Espaço, troca rápida entre Espaços e uma ação explícita para retornar ao dashboard global — quando a sidebar volta a ficar indisponível.

## Modelo de disponibilidade vs. estado da sidebar
Para evitar ambiguidades entre regra de navegação e preferência visual, esta spec separa dois eixos ortogonais:
- **Disponibilidade da sidebar (regra estrutural de navegação):** determina se a sidebar e o botão toggle existem na tela. É **disponível** apenas quando o Usuário está em `/dashboard/espacos/<id>` e a validade e a autorização de acesso àquele Espaço na conta atual estão **confirmadas**; em qualquer outra situação (rotas globais, validação/autorização pendente, falha de acesso/API ou Espaço inexistente/de terceiro), é **indisponível**.
- **Estado de apresentação da sidebar (aplicável somente quando disponível):**
  - **Desktop (`≥ 768 px`):** `expandida` (largura completa com rótulos) ou `recolhida` (rail de ícones), controlada pelo botão toggle e persistida no cookie `sidebar_state`.
  - **Mobile (`< 768 px`):** `fechada` por padrão (sem reservar largura do conteúdo) ou `aberta em drawer` ao acionar o toggle do cabeçalho, fechando automaticamente ao navegar.

## Critérios de aceite

### AC-1: Dashboard global com sidebar indisponível e largura total
- **Dado** um Usuário com sessão válida e Primeiro acesso concluído
- **Quando** acessa `/dashboard/overview`
- **Então** a sidebar está **indisponível** (não é montada nem exibe o botão toggle de recolher/expandir), o conteúdo principal ocupa toda a largura disponível da janela e preserva a saudação com data, os 4 contadores de tarefas, o calendário do mês navegável, o cartão **Espaços** (com botão `+` "Novo Espaço") e o cartão **Próximas tarefas**

### AC-2: Cabeçalho global e acesso à conta quando a sidebar está indisponível
- **Dado** um Usuário autenticado em uma rota onde a sidebar está indisponível (`/dashboard/overview`, `/dashboard/profile` e subrotas, ou `/dashboard/espacos/<id>` inválido/não pertencente à conta)
- **Quando** a página carrega
- **Então** vê um cabeçalho superior limpo contendo a marca **NEO** à esquerda (link para `/dashboard/overview`), a trilha da página ("Início", "Minha conta" ou o rótulo genérico "Espaço" — nunca dados de terceiros) e o menu do usuário à direita com apenas as opções **"Minha conta"** (leva a `/dashboard/profile`) e **"Sair"**; não há botão toggle de sidebar, busca, notificações, link do GitHub nem seletor de tema

### AC-3: Selecionar um Espaço pela página inicial
- **Dado** um Usuário em `/dashboard/overview` com um ou mais Espaços no cartão **Espaços**
- **Quando** clica (ou ativa via teclado) em um Espaço da lista
- **Então** o painel navega para `/dashboard/espacos/<id>` e, com a validade e a autorização do Espaço confirmadas, a sidebar torna-se **disponível** com o contexto daquele Espaço

### AC-4: Sidebar disponível e contextual dentro de um Espaço válido
- **Dado** um Usuário acessando `/dashboard/espacos/<id>` de um Espaço válido e pertencente à sua conta (validade e autorização confirmadas)
- **Quando** a página carrega
- **Então** a sidebar está **disponível** junto com o botão toggle no cabeçalho e apresenta:
  - a marca **NEO** no topo (link para `/dashboard/overview`) e uma opção explícita **"Voltar ao Início"** apontando para `/dashboard/overview`;
  - o contexto do **Espaço selecionado** (ícone, cor do tipo e nome em destaque) com o item ativo **"Visão geral"** (`/dashboard/espacos/<id>`, marcado com `aria-current="page"`);
  - o grupo de troca rápida **"Espaços"** com os Espaços do Usuário na ordem de criação (destacando o Espaço aberto) e o item **"Novo Espaço"** abrindo o modal de criação;
  - o rodapé com o menu do usuário (**"Minha conta"** e **"Sair"**);
  - **e** respeita o estado de apresentação independente da disponibilidade: em desktop (`≥ 768 px`), alterna entre **expandida** e **recolhida** conforme o toggle e o cookie `sidebar_state`; em mobile (`< 768 px`), inicia **fechada** e abre em drawer pelo toggle

### AC-5: Retornar ao dashboard global torna a sidebar indisponível
- **Dado** um Usuário dentro de um Espaço (`/dashboard/espacos/<id>`) com a sidebar disponível
- **Quando** clica em **"Voltar ao Início"** (ou na marca **NEO** na sidebar)
- **Então** o painel navega para `/dashboard/overview`, a sidebar volta a ficar **indisponível** e o conteúdo volta a ocupar toda a largura disponível (mantendo a preferência `sidebar_state` apenas para futuras visitas a Espaços válidos)

### AC-6: Consistência ao recarregar, validação pendente e Espaço inexistente ou de terceiros
- **Dado** que a disponibilidade da sidebar é derivada exclusivamente da rota atual e da confirmação de validade e autorização do Espaço na conta do Usuário
- **Quando** ocorre carregamento inicial, recarga da página (F5) ou acesso direto por URL:
  - **enquanto a validade ou a autorização de acesso estiverem pendentes** (consulta ou recarga de `GET /v1/me` em andamento, ou contexto do Usuário ainda não resolvido) → a sidebar permanece **indisponível/oculta** até a confirmação, sem flash de sidebar nem exposição prematura de navegação;
  - **em `/dashboard/overview` ou `/dashboard/profile`** → a sidebar permanece **indisponível**, mesmo que o cookie `sidebar_state=true` esteja definido;
  - **em `/dashboard/espacos/<id>` de um Espaço válido e pertencente ao Usuário** → a sidebar permanece **disponível** com o contexto daquele Espaço (no estado expandido/recolhido em desktop ou fechado em mobile);
  - **em `/dashboard/espacos/<id>` cujo ID não existe ou pertence a outro Usuário** → ambos recebem **exatamente o mesmo tratamento**: sidebar **indisponível**, cabeçalho global com trilha genérica `"Espaço"`, título `"Espaço não encontrado | NEO"`, conteúdo `"Espaço não encontrado"` ("Este Espaço não existe ou não pertence à sua conta.") e link `"Ir para o Início"`, sem expor nome, tipo, existência ou qualquer informação de terceiros

### AC-7: Criação de Espaço por qualquer ponto de entrada, preservação de contratos, responsividade e acessibilidade
- **Dado** o painel nas rotas `/dashboard/overview`, `/dashboard/profile` e `/dashboard/espacos/<id>`
- **Quando** o Usuário cria um novo Espaço pelo botão `+` ("Novo Espaço") da página inicial ou pelo item **"Novo Espaço"** da sidebar, navega pelo teclado ou usa telas estreitas (`< 768 px`) e largas (`≥ 1280 px`)
- **Então**:
  - **independentemente do ponto de entrada** (página inicial ou sidebar de outro Espaço), concluir a criação com sucesso (`201`) fecha o modal e **redireciona para `/dashboard/espacos/<novo-id>`**; enquanto a atualização/validação da conta estiver pendente, a sidebar permanece oculta e, ao confirmar o novo Espaço, o dashboard dele é exibido com a sidebar disponível e contextualizada para o Espaço criado;
  - a arquitetura (`auth.protect()`, `NeoAccessGuard`, `CriarEspacoProvider`/`CriarEspacoModal`, sem mudanças em API/banco/CLI), o Design System (tema único NEO escuro, primitivos `web/src/components/ui/`, `PERFIS_DE_TIPO`) e todos os contratos anteriores não substituídos (0036, 0037, 0038, 0039 AC-1/3/5/6/7 e 0040 AC-1 a AC-14) permanecem sem regressão;
  - não há rolagem horizontal nem deslocamentos visuais desnecessários na transição entre dashboard global e Espaço;
  - o link "Pular para o conteúdo", foco visível, `aria-label`, `aria-current="page"` e o fechamento automático do drawer mobile ao navegar são preservados

## Matriz de decisão

| Rota atual | Validade e autorização do Espaço | Disponibilidade da sidebar | Estado de apresentação (quando disponível) | Toggle no cabeçalho | Menu do usuário | Conteúdo exibido | AC |
|---|---|---|---|---|---|---|---|
| Qualquer `/dashboard/*` | **Pendente** (carregando ou recarregando `/v1/me`) | Indisponível | — | Não | — | Estado de carregamento (`NeoAccessGuard`) sem sidebar | AC-6, AC-7 |
| Qualquer `/dashboard/*` | **Negada ou erro** (401, 403 ou 5xx) | Indisponível | — | Não | — | Fluxo da 0037 (encerrar sessão / Acesso não liberado / API indisponível) | AC-6, AC-7 |
| `/dashboard/overview` | Não aplicável (rota global) | Indisponível | — (`sidebar_state` ignorado) | Não | Cabeçalho (direita) | Dashboard global em largura total | AC-1, AC-2, AC-5, AC-6 |
| `/dashboard/profile` (e subrotas) | Não aplicável (rota global) | Indisponível | — (`sidebar_state` ignorado) | Não | Cabeçalho (direita) | Minha conta (Clerk) em largura total | AC-2, AC-6 |
| `/dashboard/espacos/<id>` | **Confirmada** (existe e pertence ao Usuário) | Disponível | Desktop: expandida ou recolhida (`sidebar_state`) · Mobile: fechada (drawer via toggle) | Sim | Rodapé da sidebar | Dashboard do Espaço + sidebar contextual | AC-3, AC-4, AC-6, AC-7 |
| `/dashboard/espacos/<id>` | **Inexistente ou de outro Usuário** (tratamento idêntico) | Indisponível | — (`sidebar_state` ignorado) | Não | Cabeçalho (direita) | "Espaço não encontrado" + link "Ir para o Início" (zero dados de terceiros) | AC-2, AC-6 |

## Casos de borda e erros
- **Espaço inexistente vs. Espaço pertencente a outro Usuário** → resposta visual, título da página (`Espaço não encontrado | NEO`), trilha (`Espaço`), indisponibilidade da sidebar e mensagem neutra são **idênticos**, impedindo enumeração ou exposição de dados de terceiros.
- **Validação/autorização pendente na entrada direta em `/dashboard/espacos/<id>` ou logo após criar Espaço** → a sidebar não aparece otimisticamente antes de `GET /v1/me` confirmar a sessão, a autorização e a presença do Espaço na lista da conta.
- **Cookie `sidebar_state` persistido de visita anterior a um Espaço** → ignorado em qualquer rota onde a sidebar esteja indisponível (`/dashboard/overview`, `/dashboard/profile`, Espaço inexistente/de terceiro); volta a determinar o estado expandido/recolhido em desktop assim que o Usuário entra em um Espaço válido.
- **Mobile (`< 768 px`)** → quando a sidebar está indisponível, não há botão toggle nem drawer; quando disponível em um Espaço válido, inicia fechada (sem deslocar o conteúdo), abre em drawer pelo toggle e fecha automaticamente ao clicar em "Voltar ao Início", em outro Espaço ou em "Novo Espaço".
- **Criação de Espaço com erro (422 / 5xx / 401) ou cancelamento** → preserva integralmente os contratos da 0040 (AC-11 e AC-12): não redireciona, não altera a disponibilidade atual da sidebar e mantém os dados no modal em caso de erro.
- **Nome de Espaço longo** → truncado com reticências (`truncate`) e nome completo no atributo `title`, tanto no cartão **Espaços** da home quanto no contexto da sidebar.
- **Usuário sem Espaços em `/dashboard/overview`** → cartão **Espaços** mostra "Nenhum Espaço ainda." com botão `+` funcional e sidebar indisponível.
- **Trocar diretamente de um Espaço válido para outro pela sidebar** → a sidebar permanece disponível sem piscar nem perder o estado expandido/recolhido em desktop, atualizando imediatamente o contexto (cor, ícone, nome e item ativo).

## Fora de escopo
> Vinculante. Não implemente nada aqui.
- Redesign completo do dashboard global ou do dashboard do Espaço.
- Alterações nas regras de negócio dos Espaços, na API FastAPI, no banco de dados ou na CLI.
- Criação de novos módulos ou rotas dentro do Espaço (Tarefas, Projetos, Calendário do Espaço, Agenda, Hábitos, Agentes).
- Renomear o termo ubíquo **Espaço** para "Workspace" no código, na UI ou no glossário.
- Alterar o fluxo de login, Primeiro acesso (`/primeiro-acesso`) ou Boas-vindas (`/boas-vindas`).

## Rastreabilidade e contratos
- **Contratos preservados integralmente:** [0036 — Login](../0036-login-painel-web/spec.md), [0037 — API e primeiro acesso](../0037-api-fundacao-primeiro-acesso/spec.md), [0038 — Página inicial](../0038-home-painel/spec.md), [0039 — Painel só com o Neo](../0039-limpeza-template-painel/spec.md) (`AC-1`, `AC-3`, `AC-5`, `AC-6`, `AC-7`) e [0040 — Criar Espaço](../0040-criar-espaco/spec.md) (`AC-1` a `AC-14`).
- **Contratos evoluídos pontualmente por esta feature:** `0039` (`AC-2` e `AC-4`: sidebar e cabeçalho passam a responder à disponibilidade condicional ao contexto de Espaço) e `0040` (`AC-15`: atalhos de Espaços na sidebar coexistem com o contexto do Espaço selecionado e aparecem apenas quando a sidebar está disponível).
- **ADRs relacionados:** [ADR-0010](../../docs/architecture/adr/0010-painel-web-nextjs-com-clerk.md)
