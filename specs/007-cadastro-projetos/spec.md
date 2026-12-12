# Feature Specification: Cadastro e configuração de projetos

**Feature Branch**: `007-cadastro-projetos` | **Created**: 2026-12-11 | **Status**: Draft (aguardando revisão)

**Input**: texto "Neo — Cadastro e Configuração de Projetos" (seções 1–14; a 14 chegou cortada em "Garantir").

Vocabulário: ver `specs/005-workspaces/spec.md`. **Projeto** = `workprojects.WorkProject`, dentro de um Workspace.

## Decisões confirmadas pelo usuário
1. O novo cadastro é do **Projeto interno**, não do Workspace.
2. O módulo de documentação não existe: a seção 10 vai para o **backlog**.
3. Tokens de integração ficam criptografados no banco (biblioteca `cryptography`).
4. Spec, plano e tarefas são revisados antes do código.

## User Scenarios & Testing

### US1 — Criar e configurar um projeto (P1)
Crio um projeto informando só nome e tipo; depois completo identificação e planejamento nas configurações.
1. **Dado** um workspace, **quando** salvo só nome e tipo, **então** o projeto é criado com slug automático.
2. **Dado** um projeto de evolução contínua, **então** não se exige prazo e ele nunca aparece como atrasado.
3. **Dado** um projeto existente antes desta entrega, **então** nome, descrição, status, prioridade, datas, tarefas e reuniões continuam iguais.

**Teste independente**: criar, editar e arquivar um projeto sem nenhum outro módulo.

### US2 — Navegar dentro do projeto (P1)
Com um projeto selecionado, a sidebar mostra os módulos dele e o dashboard mostra só o que há cadastrado.
1. **Dado** um projeto sem repositórios nem domínios, **então** o dashboard não mostra esses cards.
2. **Dado** um projeto selecionado, **quando** abro Tarefas, Kanban ou Calendário, **então** vejo só os dados dele.
3. "Voltar ao Workspace Global" leva ao início.

### US3 — Repositórios, domínios e infraestrutura (P2)
Registro repositórios, domínios/URLs, recursos e a stack, com atalhos e datas de renovação no calendário.
1. **Dado** um domínio com data de renovação, **então** ele aparece no calendário do projeto, do workspace e global.
2. **Dado** um repositório principal, **quando** marco outro, **então** só o novo fica principal.

### US4 — Orçamento e financeiro do projeto (P2)
Defino orçamento inicial e máximo, vinculo lançamentos ao projeto e acompanho o uso.
1. **Dado** orçamento máximo 1.000 e despesas liquidadas de 1.000 ou mais, **então** há alerta com texto e ícone.
2. O alerta **não** impede novos lançamentos.
3. Sem orçamento informado, não há percentual nem alerta.

### US5 — Épicos, roadmap e anotações por projeto (P2)
Vinculo épicos, marcos, anotações e compromissos a um projeto e as páginas passam a filtrar por ele.

O Roadmap é uma linha do tempo no formato Gantt (FR-021 a FR-026).
1. **Dado** o workspace sem projeto selecionado, **quando** abro o Roadmap, **então** vejo os projetos não arquivados dele, com percentual de conclusão.
2. **Dado** um projeto selecionado, **então** vejo só os épicos e marcos dele.
3. **Dado** um projeto de evolução contínua com início, **então** a barra não tem término e ele nunca aparece como atrasado.
4. **Dado** um item sem datas ou com uma só, **então** nenhum prazo é inventado: vejo o aviso em texto ou um ponto na única data.

### US6 — Gerenciador externo de tarefas (P3)
Conecto GitHub Issues, GitHub Projects ou Trello, testo a conexão, sincronizo manualmente e abro a tarefa na origem.
1. **Quando** sincronizo duas vezes sem mudanças, **então** nenhuma tarefa é duplicada.
2. **Dado** uma tarefa alterada dos dois lados, **então** nada é sobrescrito sem eu escolher.
3. **Dado** um token inválido, **então** vejo o erro e os dados locais permanecem.

### Edge Cases
- Nome repetido no workspace; slug colidindo recebe sufixo. Renomear não muda o slug.
- Arquivar e restaurar preserva o status anterior.
- Excluir projeto: tarefas, reuniões, lançamentos, épicos, marcos, anotações e compromissos ficam no workspace, sem projeto; repositórios, domínios, recursos e conexão são excluídos (a confirmação informa isso).
- Workspace com financeiro desligado: a área financeira do projeto explica como ligar; orçamento pode ser informado.
- Lançamentos em moeda diferente da do workspace ficam fora do orçamento, com aviso.
- Chave de criptografia ausente: integrações indisponíveis com mensagem; o resto funciona.
- Item apagado na origem: a tarefa local é mantida e marcada como "removida na origem".

## Requirements

### Identificação e planejamento
- **FR-001** Formulário em seções: Identificação, Planejamento, Gestão de tarefas, Repositórios Git, Domínios e URLs, Infraestrutura, Financeiro, Documentação (esta com aviso "em breve" fora do formulário: não é exibida até existir).
- **FR-027** (2026-12-12, substitui o trecho de FR-001 sobre Documentação) O formulário é um único envio dividido em 5 passos: **Identificação** · **Planejamento** · **Desenvolvimento** (Gestão de tarefas, Repositórios Git) · **Ambiente** (Domínios e URLs, Infraestrutura) · **Gestão** (Financeiro, Documentação "em breve"). No cadastro há "Voltar"/"Próximo" e "Criar projeto" em qualquer passo; nas configurações a navegação é livre. Erro abre o passo correspondente. Enquanto a US6 não existir, Gestão de tarefas guarda só provedor, URL e identificador, sem credencial.
- **FR-002** Obrigatórios só **nome** e **tipo**. Vale também para a criação rápida.
- **FR-003** Identificação: nome, slug automático, descrição resumida, descrição detalhada (Markdown), tipo, cor, ícone, tags, status, prioridade, favorito.
- **FR-004** Status: Ideia, Planejamento, Em andamento, Pausado, Bloqueado, Concluído, Arquivado, Cancelado.
- **FR-005** Planejamento: objetivo, contexto e justificativa, escopo, resultados esperados, critérios de sucesso, restrições, riscos, início, prazo, ciclo de vida (prazo definido | evolução contínua).

### Gestão de tarefas
- **FR-006** Provedor: GitHub Projects, GitHub Issues, Trello, Ocara ou Nenhum (padrão). O gerenciamento interno de tarefas continua sempre disponível.
- **FR-007** Configuração: provedor, URL, identificador do projeto/board, credencial, status da conexão, última sincronização. A credencial é criptografada e nunca é exibida de volta.
- **FR-008** Testar conexão; consultar tarefas, status, prioridades e prazos; criar e atualizar quando a API permitir; sincronizar manualmente; abrir na origem; indicadores no dashboard.
- **FR-009** Sincronização sem duplicatas; origem sempre identificada (texto e ícone); envio ao provedor só por ação explícita.
- **FR-010** Ocara só é implementado a partir da especificação oficial de endpoints. **Até ela ser fornecida**, aparece como "em breve".

### Repositórios, domínios, infraestrutura
- **FR-011** Vários repositórios: nome, URL, proprietário, branch principal, descrição, finalidade, principal; provedor GitHub, Bitbucket ou Nenhum.
- **FR-012** Vários domínios/URLs: nome, domínio, URL, finalidade, ambiente, registrador, DNS, data e custo de renovação, renovação automática, principal.
- **FR-013** Recursos: nome, tipo, provedor, ambiente, hostname/URL, descrição, custo recorrente, periodicidade, renovação, status. Stack tecnológica do projeto.
- **FR-014** Campos comuns recusam segredos evidentes (URL com usuário:senha, chave privada, prefixos de token conhecidos) e avisam que senhas, chaves, tokens e `.env` não pertencem ali.
- **FR-015** Renovações de domínios e recursos aparecem no calendário; o custo pode, por ação do usuário, gerar despesa recorrente no financeiro (uma só por item).

### Financeiro
- **FR-016** Orçamento inicial e máximo, opcionais; máximo ≥ inicial quando ambos existirem.
- **FR-017** Acompanhar receitas, despesas, total investido (aportes − retiradas), disponível (máximo − despesas liquidadas) e percentual usado, mais o valor comprometido (em aberto). Alerta em ≥ 100%, sem bloqueio.

### Roadmap (complementa a US5)
- **FR-021** Coluna fixa com nome e percentual de conclusão; linha do tempo por meses (padrão; semanas e trimestres continuam disponíveis); separadores discretos entre linhas e períodos; linha da data atual identificada com o texto "Hoje".
- **FR-022** Barras posicionadas proporcionalmente a início e prazo (prazo inclusivo), preenchidas pelo progresso já calculado pelo sistema (projeto: tarefas; épico: indicadores do épico). Sem base de cálculo no épico, exibe "sem tarefas".
- **FR-023** Workspace → projetos; projeto selecionado → épicos (com os filtros existentes) e marcos, ordenados pela primeira data, sem data por último. Épicos e marcos sem projeto não entram na visão do workspace: um aviso informa a quantidade e leva à lista.
- **FR-024** Evolução contínua: barra aberta a partir do início; sem início, só texto. Uma única data: ponto na data. Nenhuma data: "Sem datas definidas". Nenhum prazo é inventado.
- **FR-025** O intervalo cobre todas as datas (limite de 36 meses, 52 semanas ou 20 trimestres; o que ficar fora é informado em texto). A rolagem horizontal fica dentro da linha do tempo, com a coluna de nomes fixa, e abre mostrando o dia atual.
- **FR-026** Cores somente por tokens `--neo-*`, por significado (projeto, épico, marco, concluído, atrasado); a cor escolhida pelo usuário para o item não é usada no Roadmap. Estado sempre também em texto.

### Dashboard e navegação
- **FR-018** Dashboard: informações gerais, progresso, tarefas, épicos/macros, próximas entregas, financeiro, repositórios, gerenciador, domínios, infraestrutura, renovações. Cards só quando há dados; atalhos externos abrem em nova aba.
- **FR-019** Sidebar do projeto: **Planejamento** (Visão geral, Objetivos e escopo, Épicos e macros, Roadmap), **Execução** (Tarefas, Kanban, Calendário, Reuniões), **Recursos** (Repositórios Git, Gerenciador de tarefas, Domínios e URLs, Infraestrutura), **Gestão** (Financeiro, Anotações), **Configurações** (Configurações do projeto, Voltar ao workspace, Voltar ao Workspace Global).
- **FR-020** Todo registro é filtrado por dono; todo identificador recebido é validado contra dono, workspace e projeto.

### Fora de escopo (backlog)
Documentação e recursos (seção 10); módulos dinâmicos; templates de projeto; dashboards personalizáveis; comunicação; equipes; commits/PRs/pipelines/releases; revisão da arquitetura de dados.

### Key Entities
Projeto (ampliado), Repositório, Domínio, Recurso de infraestrutura, Conexão de tarefas, Vínculo externo de tarefa.

## Success Criteria
- **SC-001** Criar um projeto exige 2 campos e menos de 30 segundos.
- **SC-002** 100% dos projetos existentes permanecem com os mesmos dados após a atualização.
- **SC-003** Sincronizações repetidas sem mudança geram 0 tarefas novas.
- **SC-004** Nenhum token aparece em tela, log ou mensagem de erro.
- **SC-005** Páginas sem rolagem horizontal a 390px, nos temas claro e escuro.

## Conformidade visual
Layouts, padrões e componentes existentes; estados vazio, erro, carregando e validação; WCAG 2.2 AA.

## Assumptions
- **Tipo de projeto** é uma lista fixa própria (Aplicação web, Aplicativo mobile, API/Backend, Site, Infraestrutura, Automação, Firmware, Pesquisa, Estudo, Outro); os "tipos de workspace" são áreas da vida e não servem aqui. Projetos existentes recebem "Outro".
- "Reuniões" entra na sidebar em Execução porque o módulo já tem vínculo com projeto.
- O projeto não muda de workspace.
- O cabeçalho mantém o seletor de projetos; escolher um projeto passa a trocar a sidebar (ajusta a spec 006).
- O fim cortado da seção 14 é coberto pela constituição e pelo AGENTS.md (testes, design system, isolamento).
