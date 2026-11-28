---
name: spec
description: Contrato da feature 0044 — fundação do domínio de Projetos, API transacional/idempotente, jornada de cadastro em 4 etapas e visão geral inicial no Espaço Trabalho.
alwaysApply: true
---

# Spec — Cadastro de Projetos no Espaço Trabalho

> **Fonte da verdade.** Status: implementado (28/11/2026) · Tier: arquitetural
> Termos conforme [domain.md](./domain.md) e [glossário](../../docs/glossary.md) (a atualizar na implementação).
> Evolui pontualmente a navegação do Espaço Trabalho da [spec 0042](../0042-navegacao-espaco-trabalho/spec.md), habilitando **Projetos → Criar novo Projeto**, e preserva integralmente os contratos [0040](../0040-criar-espaco/spec.md), [0041](../0041-navegacao-contextual-espaco/spec.md) e [0043](../0043-organizacao-sidebar-contextual/spec.md).

## Resumo
Introduz o bounded context **Projetos** desacoplado de ferramentas externas (Git/Clientes), habilita o acesso a **Projetos → Criar novo Projeto** exclusivamente na sidebar de um **Espaço Trabalho** autorizado e entrega uma jornada progressiva em **4 etapas** com persistência atômica em PostgreSQL via API FastAPI e redirecionamento para a **visão geral do Projeto**.

## Critérios de aceite

### AC-1: Acesso à jornada e preservação da sidebar contextual
- **Dado** um Usuário autenticado com Primeiro acesso concluído navegando no painel
- **Quando**:
  1. acessa um Espaço do tipo **Trabalho** pertencente à sua conta e aciona **Projetos → Criar novo Projeto** na sidebar (ou acessa diretamente `/dashboard/espacos/<id>/projetos/novo`);
  2. acessa um Espaço do tipo **Estudos**, **Hobbies** ou **Pessoal**, ou acessa a URL de criação para um tipo não suportado;
  3. acessa `/dashboard/espacos/<id>/projetos/novo` para um Espaço inexistente ou pertencente a outro Usuário
- **Então**:
  1. no Espaço **Trabalho**, o item **Projetos → Criar novo Projeto** está habilitado (sem selo `"Em breve"`), abre a página dedicada ao cadastro identificando o **Espaço proprietário**, mantém a **sidebar contextual** da 0043 disponível, inicia o grupo **Projetos** expandido e destaca **Criar novo Projeto** como item ativo (`aria-current="page"`);
  2. nos demais tipos de Espaço (`estudos`, `hobbies`, `pessoal`), a sidebar não exibe a jornada de Projetos, e o acesso direto por URL exibe bloqueio informativo claro com retorno ao dashboard do Espaço sem renderizar o formulário;
  3. para Espaço inexistente ou de terceiro, o painel exibe o tratamento neutro idêntico da 0041 (`Espaço não encontrado`, sidebar indisponível, sem dados de terceiros).

### AC-2: Formulário progressivo em 4 etapas, validação e navegação segura
- **Dado** o Usuário autenticado na página `/dashboard/espacos/<id>/projetos/novo` de um Espaço Trabalho válido
- **Quando** percorre o formulário progressivo
- **Então**:
  - vê indicador de progresso claro com as **4 etapas na ordem**: **01 Identificação** → **02 Planejamento** → **03 Configuração de recursos** → **04 Revisão e criação**;
  - na **Etapa 01 (Identificação)** preenche: **Nome do Projeto** (obrigatório, 1–100 caracteres após remover espaços), **Descrição** (opcional, até 2000), **Objetivo** (opcional, até 1000) e **Tipo de Projeto** (`Desenvolvimento de Software`, `Comercial`, `Operacional`, `Pesquisa`, `Marketing`, `Personalizado`), sem exigir nem exibir campos dependentes de Clientes;
  - consegue avançar da Etapa 01 à Etapa 04 e confirmar a criação informando **somente o Nome do Projeto** (os demais campos assumem seus valores padrão ou nulos);
  - campos obrigatórios ausentes ou valores inválidos impedem o avanço para a etapa seguinte exibindo erro claro associado ao campo;
  - ao avançar e retornar entre etapas (inclusive via botões da revisão ou stepper para etapas já válidas), todos os dados preenchidos são preservados;
  - o botão **Cancelar** e tentativas de saída com alterações não salvas solicitam confirmação explícita antes de descartar o formulário;
  - durante a submissão, o envio é bloqueado contra cliques simultâneos com estado de carregamento visível; em erro da API (`422`, `500`, `503`), a tela permanece na jornada preservando integralmente os dados preenchidos e exibindo feedback acionável.

### AC-3: Ciclo de vida, planejamento adaptativo e regras de horas/datas
- **Dado** o Usuário na **Etapa 02 (Planejamento)**
- **Quando** seleciona ou altera o **Tipo de Projeto** e o **Ciclo de vida** (`Prazo definido` vs `Evolução contínua`), e informa **Prioridade** (`Baixa`, `Normal` [padrão], `Alta`, `Urgente`), **Metodologia** (`Kanban` [padrão], `Scrum`, `Lista de tarefas`, `Personalizada`), datas e horas
- **Então**:
  - ao selecionar **Desenvolvimento de Software** na Etapa 01 sem ter escolhido ciclo de vida manualmente, a Etapa 02 sugere **Evolução contínua**, mantendo livre a troca para **Prazo definido**;
  - para **Prazo definido**, exibe **Data de início** (opcional), **Prazo final** (opcional) e **Estimativa total de horas** (opcional);
  - para **Evolução contínua**, exibe **Data de início** (opcional), **Meta semanal de horas** (opcional) e **Estimativa total de horas** (opcional), **sem** exigir nem exibir prazo final;
  - nenhuma combinação exige obrigatoriamente `prazo_final`, datas opcionais vazias são persistidas como `null`, `prazo_final < data_inicio` é rejeitado, `estimativa_horas < 0` é rejeitada, `meta_semanal_horas` aceita apenas valores de `0` a `168` de forma independente da meta semanal do Espaço, e campos incompatíveis com o ciclo de vida selecionado são tratados de forma consistente sem vazar lixo na persistência;
  - Projetos sem `prazo_final` nunca são classificados nem exibidos como atrasados.

### AC-4: Configuração modular de recursos sem acoplamento externo
- **Dado** o Usuário na **Etapa 03 (Configuração de recursos)** e na **Etapa 04 (Revisão e criação)**
- **Quando** revisa ou alterna os 9 recursos disponíveis
- **Então**:
  - os recursos iniciam com os valores padrão: **Ativados** (`Tarefas`, `Épicos`, `Roadmap`, `Controle de horas`, `Documentação`) e **Desativados** (`Controle financeiro`, `Git e Deploys`, `Agentes e Skills`, `Workflows e Automações`);
  - todos os recursos ainda não implementados são claramente identificados como funcionalidades futuras (selo **"Em breve"** / **"Funcionalidade futura"**);
  - marcar ou desmarcar qualquer combinação (incluindo todos desativados ou todos ativados, inclusive `Git e Deploys` em Projetos de Software) **não** solicita URL/branch Git, **não** exige autenticação externa, **não** cria registros fictícios e apenas persiste as 9 preferências booleanas;
  - a Etapa 04 exibe o resumo consolidado (Espaço proprietário, nome, descrição, objetivo, tipo, ciclo de vida, prioridade, metodologia, data de início, prazo final quando informado, estimativa de horas quando informada, meta semanal quando informada e recursos selecionados), permitindo editar etapas anteriores, cancelar ou confirmar.

### AC-5: Persistência atômica, idempotência e contratos da API FastAPI
- **Dado** uma requisição autenticada contra a API FastAPI (`/v1`)
- **Quando**:
  1. `POST /v1/espacos/{espaco_id}/projetos` é enviado com `nome` válido e demais campos opcionais válidos;
  2. ocorre falha ao gravar a configuração após inserir o Projeto na mesma transação;
  3. o mesmo cliente reenvia `POST /v1/espacos/{espaco_id}/projetos` com a mesma chave no cabeçalho `Idempotency-Key` para o mesmo Espaço (com mesmo payload ou com payload diferente);
  4. `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}` e `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}/configuracao` são consultados após a criação (ou após recarregar o painel com F5) e `GET /v1/me` retorna os Espaços atualizados
- **Então**:
  1. `POST` retorna `201 Created` persistindo `projetos` e `projeto_configuracoes` em transação única, com `status = "planejamento"`, `data_encerramento = null`, `criado_por_usuario_id` do Usuário autenticado e integridade referencial válida; usando padrões `tipo = "desenvolvimento_software"`, `ciclo_vida = "evolucao_continua"`, `prioridade = "normal"`, `metodologia = "kanban"` quando omitidos;
  2. qualquer falha parcial executa rollback completo (nenhum Projeto órfão sem configuração é persistido);
  3. com a mesma `Idempotency-Key` e o **mesmo payload**, retorna `200 OK` com o mesmo Projeto sem duplicar registros; com a mesma `Idempotency-Key` e **payload diferente**, retorna `409 Conflict` (`erro: "idempotencia_conflitante"`). No frontend, qualquer alteração nos dados da submissão gera nova chave; dois Projetos com o mesmo nome sem mesma `Idempotency-Key` são permitidos;
  4. ambos os `GET` retornam `200 OK` com os dados reais persistidos, mantidos integralmente após recarregar a página, e `GET /v1/me` devolve `projetos_ativos` real (nunca valores fictícios) refletido no dashboard do Espaço.

### AC-6: Segurança, validação no backend e isolamento multi-tenant
- **Dado** dois Usuários autenticados (`A` e `B`) e múltiplos Espaços (`Trabalho 1`, `Trabalho 2`, `Estudos 1`)
- **Quando** um ator tenta via API ou URL direta:
  - criar Projeto sem token ou com token inválido/expirado (`401`);
  - criar Projeto fora da lista de permissão (`403`) ou antes do Primeiro acesso (`409`);
  - criar ou consultar Projeto informando `espaco_id` inexistente, `espaco_id` de outro Usuário ou UUID inválido;
  - criar Projeto em Espaço próprio que não seja do tipo `trabalho`;
  - consultar `GET .../espacos/{trabalho_2}/projetos/{projeto_de_trabalho_1}` (manipulação cruzada de Espaço) ou `projeto_id` de outro Usuário
- **Então**:
  - todas as regras de autorização e invariantes são validadas no backend independentemente do frontend;
  - Espaço inexistente, de outro Usuário ou UUID malformado retorna `404` uniforme (`espaco_nao_encontrado`); dentro de um Espaço válido do Usuário, Projeto inexistente, de outro Espaço ou UUID malformado retorna `404` uniforme (`projeto_nao_encontrado`), nunca revelando existência ou metadados de terceiros;
  - tentativa de criação em tipo não suportado retorna `422` (`tipo_espaco_nao_suportado`); campos incompatíveis com o ciclo de vida retornam `422` (`dados_invalidos`);
  - logs de aplicação/API nunca registram tokens, e-mail completo, nome, descrição ou objetivo do Projeto.

### AC-7: Pós-criação e visão geral inicial do Projeto
- **Dado** um Projeto recém-criado com sucesso em `/dashboard/espacos/<id>/projetos/novo`
- **Quando** o painel conclui a criação e o Usuário acessa `/dashboard/espacos/<id>/projetos/<projetoId>` (inclusive por URL direta ou após F5)
- **Então**:
  - um feedback visual de sucesso é exibido (`toast`) e o painel redireciona para `/dashboard/espacos/<id>/projetos/<projetoId>`;
  - o cabeçalho da visão geral exibe: **Nome do Projeto**, **identificação do Espaço proprietário**, **Tipo**, **Status** (`Planejamento`), **Prioridade** e **Ciclo de vida**;
  - o corpo exibe apenas dados reais persistidos: Descrição, Objetivo, Metodologia, Data de início, Prazo final (ou `"Sem prazo definido"`, **sem** indicador de atraso quando ausente), Estimativa de horas (quando informada), Meta semanal (quando informada) e os 9 **Recursos selecionados** com seus respectivos estados e selo `"Em breve"` para os módulos futuros;
  - a navegação interna do Projeto apresenta **Visão geral** (ativa) e as entradas preparadas **Tarefas**, **Épicos**, **Roadmap**, **Documentação** e **Configurações** identificadas como `"Em breve"` (não navegáveis, sem erro/404);
  - a sidebar contextual do Espaço Trabalho permanece disponível seguindo a organização da feature 0043;
  - se o **Espaço** não existir ou pertencer a terceiros, exibe tratamento neutro `"Espaço não encontrado"` (sidebar indisponível); se o **Espaço** for válido e autorizado mas o **Projeto** não existir ou pertencer a outro Espaço, exibe `"Projeto não encontrado"` preservando a sidebar contextual do Espaço (`0041`).

### AC-8: Qualidade, acessibilidade, responsividade e regressão zero
- **Dado** a suíte completa de backend (`pytest`) e frontend (`vitest`)
- **Quando** os quality gates são executados
- **Então**:
  - todo o wizard e a visão geral funcionam por teclado (`Tab`, `Enter`, `Espaço`), com `aria-label`, `aria-current`, `aria-invalid`/`aria-describedby` e anúncios compatíveis com leitores de tela, sem rolagem horizontal em mobile (`375 px`) nem desktop (`1440 px`);
  - os testes unitários, de integração (com rollback), de contrato da API, de isolamento multi-usuário/multi-espaço e de UI passam integralmente com cobertura superior a **90%**;
  - `ruff`, `mypy`, `typecheck`, `oxlint`, `oxfmt`, `next build` e `audit-esteira` passam sem erros, com **zero regressões** nos contratos `0036`–`0043`.

## Matriz de decisão

| Situação / Entradas | Validade & Autorização | Ciclo de vida | Campo incompatível / Erro | Status HTTP / UI esperada | AC |
|---|---|---|---|---|---|
| Espaço Trabalho próprio, payload só com `nome` | Confirmadas | Sugerido (`evolucao_continua` p/ Software) | Nenhum | `201 Created` (`status="planejamento"`, defaults aplicados) → Visão geral | AC-2, AC-3, AC-5, AC-7 |
| Espaço Trabalho próprio + `Idempotency-Key` repetida (mesmo payload) | Confirmadas | Válido | Nenhum | `200 OK` retorna o mesmo Projeto sem duplicar | AC-5 |
| Espaço Trabalho próprio + `Idempotency-Key` repetida (payload diferente) | Confirmadas | Válido | `idempotencia_conflitante` | `409 Conflict` sem alterar o Projeto existente; frontend gera nova chave ao alterar dados | AC-5 |
| Espaço próprio do tipo `estudos` / `hobbies` / `pessoal` | Usuário autorizado, tipo inválido | — | `tipo_espaco_nao_suportado` | API `422` · UI mostra bloqueio sem formulário e sem item na sidebar | AC-1, AC-6 |
| Espaço inexistente, de outro Usuário ou UUID inválido | Inexistente / não autorizado | — | `espaco_nao_encontrado` | API `404` uniforme · UI `"Espaço não encontrado"` sem sidebar | AC-1, AC-6 |
| `GET` de Projeto pertencente a outro Espaço do mesmo Usuário | Espaços do mesmo Usuário, vínculo trocado | — | `projeto_nao_encontrado` | API `404` uniforme · UI `"Projeto não encontrado"` | AC-6, AC-7 |
| `prazo_definido` com `meta_semanal_horas` preenchida | Confirmadas | `prazo_definido` | Violação de ciclo de vida | Wizard oculta/limpa campo incompatível · API rejeita `422 dados_invalidos` | AC-3, AC-6 |
| `evolucao_continua` com `prazo_final` preenchido | Confirmadas | `evolucao_continua` | Violação de ciclo de vida | Wizard oculta/limpa campo incompatível · API rejeita `422 dados_invalidos` | AC-3, AC-6 |
| `prazo_final < data_inicio` ou `estimativa_horas < 0` ou `meta_semanal_horas > 168` | Confirmadas | Qualquer | `dados_invalidos` | Bloqueio no avanço da Etapa 02 · API `422` com `campo` | AC-2, AC-3, AC-6 |
| Falha ao gravar `projeto_configuracoes` no banco | Confirmadas | Válido | Exceção na transação | Rollback completo em `projetos`; API retorna erro sem órfãos; UI mantém dados | AC-2, AC-5, AC-8 |

## Casos de borda e erros
- **Nome vazio ou composto apenas por espaços** → trim resulta vazio; bloqueia avanço/criação com erro `422` no campo `nome`.
- **Nome superior a 100 caracteres** → bloqueia avanço e API retorna `422` no campo `nome`.
- **Projeto sem descrição nem objetivo (ou preenchidos só com espaços)** → normalizados para `null` no domínio e exibidos como não informados na visão geral.
- **Projeto sem prazo final** → permitido em ambos os ciclos de vida; persistido como `null` e exibido como `"Sem prazo definido"`, sem indicador de atraso.
- **Projeto sem data de início** → permitido e persistido como `null`.
- **Prazo final anterior à data de início** → rejeitado na Etapa 02 e com `422` (`campo: "prazo_final"`) na API.
- **Estimativa de horas ou meta semanal inválida** → negativa, não numérica ou `meta_semanal_horas > 168` rejeitada no formulário e com `422` na API.
- **Alteração do ciclo de vida durante o cadastro** → preserva todos os demais dados e preserva/oculta o campo específico do ciclo anterior sem enviá-lo de forma incompatível na criação.
- **Projeto de Software sem Git configurado** → criação concluída normalmente sem exigir URL, branch ou provedor.
- **Todos os recursos desativados vs todos ativados** → ambas as combinações são aceitas e persistidas exatamente como selecionadas.
- **Espaço inexistente ou pertencente a terceiros** → resposta `404` neutra na API e tratamento neutro no painel, idênticos entre si.
- **Sessão expirada durante o cadastro (`401`)** → erro exibido mantendo o contexto/aviso sem corromper persistência nem simular sucesso.
- **Erro de comunicação com a API (`500` / `503`)** → toast/alerta de erro exibido e todos os dados das 4 etapas preservados para nova tentativa com a mesma `Idempotency-Key`.
- **Falha parcial na persistência** → transação única garante rollback total entre `projetos` e `projeto_configuracoes`.
- **Submissão duplicada (duplo clique ou reenvio)** → botão bloqueado em estado de carregamento na UI e deduplicado por `Idempotency-Key` no backend.
- **Cancelamento do cadastro** → exige confirmação quando houver alterações não salvas e retorna ao dashboard do Espaço sem gravar dados.
- **Acesso direto à URL do Projeto** → `/dashboard/espacos/<id>/projetos/<projetoId>` carrega Projeto + configuração via API e valida Espaço/Projeto.
- **Recarregamento (F5) da visão geral do Projeto** → recupera integralmente os dados reais da API preservando a sidebar contextual do Espaço Trabalho.

## Fora de escopo
> Vinculante. Não implemente nada aqui.
- Listagem completa de Projetos (`Todos os Projetos`, próxima feature), edição e exclusão de Projetos. Note-se que o indicador `Projetos ativos` no dashboard do Espaço passa a refletir o número real persistido sem listar Projetos nem inventar valores fictícios.
- Gerenciamento de transições de status e arquivamento de Projetos.
- Gestão de equipes, permissões colaborativas e módulo de Clientes.
- Módulos operacionais de Tarefas, Épicos, Roadmap, Controle financeiro, Registro efetivo de horas e Documentação.
- Autenticação com provedores Git, vinculação/desvinculação de repositórios, sincronização de commits/branches/PRs, webhooks e monitoramento de Deploys.
- Provisionamento de Agentes e Skills e execução de Workflows e Automações.
- Alterações na jornada ou navegação dos Espaços `estudos`, `hobbies` e `pessoal`.

## Rastreabilidade
- Product: `./product.md`
- Design: `./design.md`
- Domínio: `./domain.md`
- Tasks: `./tasks.md`
- Contratos anteriores: [0040](../0040-criar-espaco/spec.md) · [0041](../0041-navegacao-contextual-espaco/spec.md) · [0042](../0042-navegacao-espaco-trabalho/spec.md) (evoluída pontualmente para habilitar `Projetos → Criar novo Projeto`) · [0043](../0043-organizacao-sidebar-contextual/spec.md)
- ADRs relacionados: [ADR-0010](../../docs/architecture/adr/0010-painel-web-nextjs-com-clerk.md) · [ADR-0011](../../docs/architecture/adr/0011-api-fastapi-com-postgresql.md) · [ADR-0012](../../docs/architecture/adr/0012-bounded-context-projetos-e-configuracao-modular.md)
