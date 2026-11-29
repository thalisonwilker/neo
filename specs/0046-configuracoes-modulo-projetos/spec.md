---
name: spec
description: Especificação e critérios de aceite em Given/When/Then da feature 0046.
alwaysApply: true
---

# Spec — 0046-configuracoes-modulo-projetos

> **Status:** em review · **Dono:** Thalyson Wilker

## Objetivo
Implementar as configurações globais do módulo Projetos dentro de cada Espaço do tipo Trabalho, permitindo estabelecer padrões de cadastro, recursos modulares, balanceamento de carga horária, alertas de prazo, visibilidade da listagem e políticas de arquivamento.

---

## Critérios de Aceite

### AC-1: Navegação e Estrutura da Página de Configurações
- **Dado** uma pessoa usuária autenticada e dentro de um Espaço Trabalho válido
- **Quando** visualiza a sidebar contextual do Espaço
- **Então** o item `Projetos → Configurações` está ativo (sem selo "Em breve") e aponta para `/dashboard/espacos/<id>/projetos/configuracoes`;
- **E** a página é renderizada com cabeçalho contextual, identificação do Espaço e 6 abas navegáveis: **Geral**, **Recursos**, **Planejamento**, **Alertas**, **Visibilidade** e **Arquivamento**.

### AC-2: Aba Geral — Padrões de Novos Projetos
- **Dado** que a pessoa acessa a aba **Geral**
- **Quando** altera os campos de padrões (tipo de projeto, ciclo de vida, metodologia e prioridade) e clica em "Salvar alterações"
- **Então** as alterações são persistidas no backend com sucesso;
- **E** ao acessar o wizard de cadastro (`/dashboard/espacos/<id>/projetos/novo`), os campos iniciais das etapas 1 e 2 vêm pré-preenchidos com esses valores padrão configurados;
- **E** projetos já existentes não sofrem nenhuma alteração cadastral.

### AC-3: Aba Recursos — Módulos Ativos por Padrão
- **Dado** que a pessoa acessa a aba **Recursos**
- **Quando** ativa ou desativa os switches dos 9 módulos (*Tarefas, Épicos, Roadmap, Controle de horas, Documentação, Controle financeiro, Git e Deploys, Agentes e Skills, Workflows e Automações*) e salva
- **Então** a configuração é salva no backend;
- **E** novos projetos criados passam a ter esses módulos como padrão na etapa 4 do wizard;
- **E** nenhuma alteração é propagada retroativamente para projetos existentes nem módulos futuros são provisionados fisicamente.

### AC-4: Aba Planejamento — Balanceamento de Carga Horária
- **Dado** que a pessoa acessa a aba **Planejamento**
- **Quando** a tela é carregada
- **Então** é exibido um painel visual contendo:
  - Meta semanal de horas do Espaço (ex.: 30h);
  - Soma das metas semanais dos projetos contínuos ativos (`planejamento`, `em_andamento`, `pausado`);
  - Horas semanais disponíveis para alocação (`meta_espaco - soma_projetos`);
  - Percentual de comprometimento da carga horária (`(soma_projetos / meta_espaco) * 100`);
  - Indicador visual de sobrecarga caso a soma ultrapasse 100%;
  - Contador de projetos contínuos ativos sem meta semanal informada;
- **E** permite selecionar e salvar uma das três políticas de governança: `livre`, `alerta` ou `restritiva`.

### AC-5: Aplicação da Política de Carga Horária no Cadastro
- **Dado** um Espaço Trabalho com política de carga horária configurada como `restritiva` e meta semanal de 30h, tendo já 25h alocadas
- **Quando** o usuário tenta cadastrar um novo projeto contínuo com meta semanal de 10h (totalizaria 35h)
- **Então** o backend rejeita a criação com HTTP 422 (`erro: sobrecarga_de_horas`);
- **E** sob a política `alerta`, a criação é aceita com HTTP 201, emitindo aviso visual de sobrecarga no painel;
- **E** sob a política `livre`, a criação é aceita normalmente sem alertas bloqueantes.

### AC-6: Aba Alertas — Prazos de Vencimento
- **Dado** que a pessoa acessa a aba **Alertas**
- **Quando** configura as opções de alerta (toggle de ativação, dias de antecedência entre 1, 3, 7, 15, 30 ou personalizado de 1 a 365, alerta de prazo próximo e alerta de prazo vencido) e salva
- **Então** as preferências são salvas no banco;
- **E** a interface deixa explícito que alertas de prazo aplicam-se apenas a projetos com ciclo de vida `prazo_definido` e com data de prazo final informada;
- **E** nenhuma simulação fictícia de notificação push/e-mail é disparada.

### AC-7: Aba Visibilidade — Filtros Padrão da Listagem
- **Dado** que a pessoa acessa a aba **Visibilidade**
- **Quando** seleciona quais status devem ser exibidos por padrão na listagem (ex.: desmarca `concluido` e `cancelado`) e salva
- **Então** ao abrir `/dashboard/espacos/<id>/projetos`, a lista aplica automaticamente esse filtro inicial;
- **E** a alteração de visibilidade não exclui nenhum projeto nem altera os contadores gerais do cabeçalho (`total_geral`, `total_filtrado`, `total_ativos`).

### AC-8: Aba Arquivamento — Política de Retenção
- **Dado** que a pessoa acessa a aba **Arquivamento**
- **Quando** define os parâmetros (toggle de arquivamento automático, dias após conclusão, dias após cancelamento e dias de inatividade cadastral sem atualizações) e salva
- **Então** a política é validada e persistida;
- **E** a interface informa com clareza que o arquivamento não é exclusão e que a rotina agendada de execução em lote será ativada em ciclo futuro;
- **E** nenhum projeto em andamento é arquivado de forma intempestiva.

### AC-9: Isolamento de Segurança e Disponibilidade
- **Dado** uma requisição para visualizar ou atualizar as configurações do módulo
- **Quando** o token for ausente ou inválido → HTTP 401;
- **Quando** o usuário não tiver permissão de acesso ao Neo → HTTP 403;
- **Quando** o `espaco_id` for inexistente ou de terceiro → HTTP 404 neutro idêntico;
- **Quando** o `espaco_id` for de um Espaço que não seja do tipo `trabalho` → HTTP 422 (`erro: tipo_espaco_nao_suportado`).

### AC-10: Responsividade e Acessibilidade
- **Dado** o painel de configurações em desktop e mobile (viewport 375px a 1440px)
- **Quando** a pessoa navega por teclado (`Tab`, `Shift+Tab`, `Enter`, `Espaço`, setas direcionais nas abas)
- **Então** todas as abas, inputs, switches, selects e botões recebem indicador visível de foco e possuem labels e roles ARIA semânticas;
- **E** não há estouro de layout ou rolagem horizontal indesejada.

---

## Casos de Borda

| Caso de Borda | Comportamento Esperado |
|---|---|
| Espaço sem registro prévio de configuração | Ao consultar `GET /.../configuracoes`, o backend cria ou retorna a entidade inicializada com os valores padrão de fábrica com integridade e idempotência. |
| Ativação de política restritiva em Espaço já sobrecarregado | A alteração da política é salva com sucesso (permitindo ao usuário congelar novas alocações). Projetos existentes são 100% preservados sem cancelamento ou alteração retroativa. Qualquer tentativa posterior de cadastrar novo projeto contínuo com meta semanal > 0 é rejeitada com HTTP 422 (`sobrecarga_de_horas`). |
| Alteração concorrente de alocação de horas sob política restritiva | A validação verifica o somatório atualizado no banco dentro da transação atômica (com bloqueio ou checagem atômica), evitando que duas requisições simultâneas excedam a meta. |
| Conflito de rotas entre `/configuracoes` e `/[projetoId]` | A rota estática `/dashboard/espacos/[id]/projetos/configuracoes` tem precedência no App Router; o segmento dinâmico `/[projetoId]` valida formato UUID e não intercepta a rota de configuração. |
| Sobrescrita de visibilidade padrão por filtros manuais | Os status configurados na aba Visibilidade servem apenas como estado inicial ao abrir a listagem; qualquer seleção manual de filtros pelo usuário sobrescreve a preferência temporariamente. |
| Configuração de visibilidade com todos os status desmarcados | A validação rejeita com HTTP 422 (pelo menos um status deve permanecer visível por padrão). |
| Dias de antecedência de alerta ou arquivamento negativos ou zero | Rejeição no frontend e HTTP 422 no backend (valores devem ser inteiros `>= 1`). |
| Espaço Trabalho com meta semanal de horas = 0 | O percentual de comprometimento e horas disponíveis tratam divisão por zero com segurança, sinalizando capacidade zero. |

---

## Fora de Escopo

- Edição de campos de projetos individuais existentes.
- Transição manual de status de projeto.
- Exclusão ou arquivamento manual imediato de projetos.
- Disparo de e-mails, webhooks ou push notifications de prazos.
- Execução de cron/worker em segundo plano para o arquivamento.
- Criação de tabelas para os módulos operacionais futuros.
