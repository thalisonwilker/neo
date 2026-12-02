---
name: spec
description: Especificação e critérios de aceite da feature 0047 — Gestão de Tarefas do Espaço Trabalho.
alwaysApply: true
---

# Spec — 0047-gestao-tarefas

> **Fonte da verdade.** Status: aprovado  
> Os critérios de aceite são (a) o contrato com o negócio, (b) o oráculo de teste,
> (c) o prompt para a implementação. Devem ser rigorosamente executáveis.

## Resumo
Disponibilizar a gestão centralizada de Tarefas operacionais na Home do Espaço Trabalho (`/dashboard/espacos/<id>/tarefas`), exigindo vinculação obrigatória a um Projeto elegível do Espaço (com recurso de tarefas habilitado e status ativo), com listagem compacta, paginação padronizada, pesquisa, filtros, transição inline de status com auditoria temporal (`concluido_em`), modal de cadastro/edição idempotente, transferência confirmada entre projetos, exclusão confirmada e indicadores estatísticos completos em tempo real.

---

## Contratos HTTP Padronizados
Todas as rotas da API FastAPI para Tarefas respeitam os seguintes códigos e convenções da arquitetura:
- **HTTP 401 Unauthorized:** Requisição sem autenticação ou com token JWT inválido/expirado.
- **HTTP 403 Forbidden:** Usuário autenticado que não possui acesso liberado na lista de permissão (`AcessoNaoLiberadoError`).
- **HTTP 404 Not Found:** Espaço, Projeto ou Tarefa inexistente, ou pertencente a outro usuário (tratamento neutro anti-enumeração).
- **HTTP 409 Conflict:** Conflito de estado ou reenvio de `Idempotency-Key` com payload divergente (`ChaveIdempotenciaConflitanteError`).
- **HTTP 422 Unprocessable Entity:** Violação de invariantes, dados inválidos (ex.: datas invertidas, paginação inválida, limites excedidos) ou tentativa de cadastrar/transferir tarefa para projeto não elegível (recurso `tarefas: false` ou status `concluido`, `cancelado` ou `arquivado`).

---

## Critérios de Aceite

### AC-1: Acesso e navegação centralizada Home → Tarefas
- **Dado** que o usuário está autenticado e com um Espaço do tipo Trabalho selecionado,
- **Quando** ele visualiza a sidebar contextual do Espaço,
- **Então** o item **Home → Tarefas** está ativo (sem rótulo "Em breve" e sem link desabilitado),
- **E** ao clicar, ele é direcionado para a rota `/dashboard/espacos/<id>/tarefas`,
- **E** a página exibe o título "Tarefas do Espaço", a barra de indicadores reais consolidada e a tabela de tarefas de todos os projetos do Espaço.

### AC-2: Acesso a tarefas a partir do contexto de Projetos
- **Dado** que o usuário navega na página "Todos os Projetos" (`/dashboard/espacos/<id>/projetos`),
- **Quando** ele clica no botão de ação rápida "Tarefas" de um determinado projeto,
- **Então** ele é redirecionado para `/dashboard/espacos/<id>/tarefas?projeto_id=<projetoId>`, com o filtro daquele projeto já aplicado na listagem;
- **E** quando o usuário acessa a visão geral de um projeto (`/dashboard/espacos/<id>/projetos/<projetoId>`),
- **Então** a aba **Tarefas** está disponível e exibe a listagem filtrada daquele projeto com as mesmas operações (sem expor links para telas de configuração individual de projeto ainda não implementadas).

### AC-3: Criação de tarefa com seleção de projeto elegível e idempotência
- **Dado** que o usuário abre o modal "Nova Tarefa",
- **Quando** ele informa:
  - Projeto vinculado (obrigatório, pertencente ao Espaço, com recurso `tarefas: true` e status em `planejamento`, `em_andamento` ou `pausado`),
  - Título (obrigatório, de 1 a 150 caracteres após trim),
  - Descrição (opcional, até 5000 caracteres),
  - Prioridade (opcional, default `normal`: `baixa`, `normal`, `alta`, `urgente`),
  - Status (opcional, default `pendente`: `pendente`, `em_andamento`, `bloqueada`, `concluida`, `cancelada`),
  - Data de início e prazo final (opcionais, com `prazo_final >= data_inicio`),
  - Estimativa de horas (opcional, Decimal `>= 0.00` e `<= 9999.99`),
- **E** envia a requisição com o header `Idempotency-Key`,
- **Então** a API persiste a tarefa e retorna `201 Created` no primeiro envio;
- **E** caso a mesma requisição seja reenviada com a mesma `Idempotency-Key` e mesmo payload (hash SHA-256 idêntico), a API retorna `200 OK` com os dados da tarefa já criada;
- **E** caso a mesma `Idempotency-Key` seja usada com payload diferente, a API retorna `409 Conflict`.

### AC-4: Pré-seleção contextual de projeto no modal Nova Tarefa
- **Dado** que o usuário aciona o modal "Nova Tarefa" a partir da aba de Tarefas da Visão Geral de um Projeto elegível, ou com o filtro de um projeto elegível ativo na listagem,
- **Quando** o modal é aberto,
- **Então** o campo "Projeto vinculado" vem pré-selecionado automaticamente com o projeto daquele contexto,
- **E** o usuário pode submeter o formulário sem necessidade de seleção manual.

### AC-5: Orientação em ausência de projetos elegíveis sem ocultar tarefas existentes
- **Dado** um Espaço Trabalho que não possui projetos elegíveis para novos cadastros (seja por ausência de projetos, por estarem com recurso `tarefas: false`, ou por estarem nos status `concluido`, `cancelado` ou `arquivado`),
- **Quando** o usuário acessa `/dashboard/espacos/<id>/tarefas`,
- **Então** todas as tarefas existentes continuam sendo listadas normalmente,
- **E** o botão "Nova Tarefa" apresenta aviso educativo claro orientando o usuário a criar um novo projeto elegível ou ajustar o status/recursos de um projeto existente para permitir novos cadastros.

### AC-6: Bloqueio estrito de tarefas sem projeto ou em projetos não elegíveis
- **Dado** uma requisição de criação de tarefa via `POST /v1/espacos/<id>/tarefas`,
- **Quando** o `projeto_id` não existir ou pertencer a outro Espaço/usuário,
- **Então** a API retorna `404 Not Found` (anti-enumeração);
- **E** quando o projeto pertencer ao Espaço, mas estiver com o recurso `tarefas: false`,
- **Então** a API rejeita com `422 Unprocessable Entity` (`projeto_sem_recurso_tarefas`);
- **E** quando o projeto pertencer ao Espaço e possuir `tarefas: true`, mas estiver com status `concluido`, `cancelado` ou `arquivado`,
- **Então** a API rejeita com `422 Unprocessable Entity` (`projeto_status_invalido_para_tarefas`).

### AC-7: Listagem compacta, busca, filtros combinados e ordenação determinística
- **Dado** que a página de tarefas é carregada,
- **Quando** o usuário aplica busca textual (case-insensitive em título e descrição) e filtros por Projeto, Status e Prioridade,
- **Então** a tabela exibe compactamente as colunas: Título, Projeto, Status, Prioridade, Prazo final, Estimativa de horas e Ações,
- **E** suporta ordenação determinística por `criado_em` (padrão decrescente), `prazo_final`, `prioridade` ou `titulo`, sempre com desempate secundário obrigatório por `id` (ASC/DESC).

### AC-8: Paginação padronizada (conforme feature 0045)
- **Dado** a consulta paginada de tarefas na API e na interface,
- **Então**:
  - A página inicial é 1 (`pagina=1`);
  - O tamanho de página padrão é 20 itens (`tamanho_pagina=20`);
  - O limite máximo permitido é 100 itens (`tamanho_pagina <= 100`);
  - Parâmetros fora dos limites (`pagina < 1` ou `tamanho_pagina < 1` ou `tamanho_pagina > 100`) retornam `422 Unprocessable Entity`;
  - Ao alterar qualquer filtro de busca, projeto, status ou prioridade na interface, a paginação reseta imediatamente para a página 1.

### AC-9: Transição de status inline e integridade de `concluido_em`
- **Dado** uma tarefa existente,
- **Quando** ela for criada diretamente com status `concluida` ou seu status for alterado inline para `concluida`,
- **Então** o campo `concluido_em` é gravado com o timestamp corrente (`now()`);
- **E** quando o status da tarefa for alterado de `concluida` para qualquer outro status (`pendente`, `em_andamento`, `bloqueada`, `cancelada`),
- **Então** o campo `concluido_em` é limpo (`null`);
- **E** quando a tarefa sofrer edições cadastrais sem alteração de status (ou o status for mantido),
- **Então** o valor original de `concluido_em` permanece inalterado.

### AC-10: Edição e exclusão de tarefas
- **Dado** uma tarefa cadastrada,
- **Quando** o usuário aciona a edição, altera campos válidos (título de 1 a 150 caracteres, descrição de até 5000, prazos consistentes, estimativa `>= 0.00`) e salva,
- **Então** os dados são persistidos via `PUT /v1/espacos/<id>/tarefas/<id>` e `atualizado_em` é renovado;
- **E** quando o usuário aciona "Excluir",
- **Então** um modal de confirmação explícito é apresentado;
- **E** após a confirmação, o sistema envia `DELETE /v1/espacos/<id>/tarefas/<id>`, remove fisicamente o registro (`204 No Content`) e atualiza os indicadores instantaneamente.

### AC-11: Transferência de tarefa entre projetos elegíveis do mesmo Espaço
- **Dado** uma tarefa existente vinculada a um Projeto A,
- **Quando** o usuário aciona a ação "Transferir Projeto",
- **Então** o sistema apresenta um diálogo de confirmação listando apenas os projetos elegíveis do mesmo Espaço (excluindo projetos de outros Espaços, projetos com `tarefas: false` e projetos com status `concluido`, `cancelado` ou `arquivado`);
- **E** ao confirmar, o sistema executa `PATCH /v1/espacos/<id>/tarefas/<id>/transferir` com o `novo_projeto_id`,
- **E** a tarefa passa a pertencer ao novo projeto, mantendo seu histórico e atualizando os indicadores de ambos os projetos e do Espaço.

### AC-12: Preservação operacional de tarefas em projetos com recurso desabilitado
- **Dado** que um projeto possuía tarefas cadastradas e teve seu recurso `tarefas` desabilitado posteriormente, ou foi encerrado (`concluido`, `cancelado` ou `arquivado`),
- **Quando** o usuário acessa a listagem geral ou visualiza o projeto,
- **Então** as tarefas já existentes continuam sendo exibidas, permitindo consulta detalhada, edição de dados, transição de status e exclusão normal,
- **E** apenas a criação de novas tarefas ou transferência de tarefas para este projeto é bloqueada (`422 Unprocessable Entity`).

### AC-13: Indicadores completos, percentual de conclusão e fuso horário
- **Dado** o conjunto de tarefas de um Espaço ou Projeto,
- **Quando** os indicadores são calculados,
- **Então** o sistema consolida:
  - `total`: total de tarefas cadastradas;
  - `pendentes`: tarefas com status `pendente`;
  - `em_andamento`: tarefas com status `em_andamento`;
  - `bloqueadas`: tarefas com status `bloqueada`;
  - `concluidas`: tarefas com status `concluida`;
  - `canceladas`: tarefas com status `cancelada`;
  - `atrasadas`: tarefas não finalizadas (`pendente`, `em_andamento` ou `bloqueada`) cujo `prazo_final` seja anterior à data civil de referência de hoje (`prazo_final < hoje`) apurada no fuso horário oficial da aplicação (`America/Sao_Paulo`, UTC-3). Tarefas sem prazo final NUNCA são consideradas atrasadas;
  - `percentual_conclusao`: apurado como `(concluidas / (total - canceladas)) * 100`, arredondado para 1 casa decimal; caso `(total - canceladas) == 0`, o percentual é exatamente `0.0%`;
- **E** esses indicadores são atualizados automaticamente após qualquer operação de criação, edição, alteração de status, transferência ou exclusão de tarefa.

### AC-14: Qualidade, isolamento multi-tenant, performance e acessibilidade
- **Dado** a entrega da funcionalidade 0047,
- **Então** os seguintes quality gates devem ser cumpridos:
  - **Pirâmide de Testes:** Cobertura de testes unitários no domínio e aplicação, testes de integração de banco de dados e testes E2E/API e de componentes Web com cobertura superior a 90%;
  - **Isolamento Multi-tenant:** Impossibilidade absoluta de consultar, criar, transferir ou manipular tarefas entre usuários ou Espaços diferentes (respostas neutras 404);
  - **Integridade Referencial:** Foreign keys estritas no banco com deleção em cascata segura ao remover um projeto pai (`ON DELETE CASCADE`);
  - **Prevenção N+1:** Consultas SQLAlchemy utilizando carregamento antecipado planejado (`joinedload` / `selectinload` de `projeto`);
  - **Acessibilidade & Responsividade:** Conformidade com padrões WCAG, atributos ARIA nos modais e seletores, navegação por teclado e sem quebra visual em resoluções mobile (375px) e desktop (1440px);
  - **Zero Regressões:** Todos os testes pré-existentes de identidade, projetos e CLI devem permanecer 100% verdes.

### AC-15: Visualização em Quadro Kanban
- **Dado** o usuário na página de Tarefas (`/dashboard/espacos/<id>/tarefas`),
- **Quando** alternar a visualização para o modo "Quadro Kanban",
- **Então** as tarefas são organizadas visualmente em 5 colunas correspondentes aos seus status: `Pendente`, `Em andamento`, `Bloqueada`, `Concluída` e `Cancelada`;
- **E** cada coluna exibe a contagem de tarefas no cabeçalho;
- **E** cada cartão exibe o título, o projeto vinculado, badge de prioridade, prazo (com badge de atrasada caso vencido), estimativa de horas e menu de ações rápidas (editar, transferir, excluir e mover de status);
- **E** arrastar e soltar (drag and drop) um cartão para outra coluna ou mover de status altera imediatamente o status da tarefa via API, recalculando os indicadores consolidados de forma reativa.

---

## Matriz de Decisão (Cálculo de Atraso e Estados)

O cálculo de atraso avalia o `status`, a presença de `prazo_final` e a data civil de referência em `America/Sao_Paulo` (`hoje`):

| Status Tarefa | Prazo Final Informado? | Comparação com `hoje` (`America/Sao_Paulo`) | Considerada Atrasada? | `concluido_em` | AC Relacionado |
|---|---|---|---|---|---|
| `pendente` | Não (`null`) | — | **Não** | `null` | AC-13 |
| `pendente` | Sim | `prazo_final >= hoje` | **Não** | `null` | AC-13 |
| `pendente` | Sim | `prazo_final < hoje` | **Sim** | `null` | AC-13 |
| `em_andamento` | Sim | `prazo_final < hoje` | **Sim** | `null` | AC-13 |
| `bloqueada` | Sim | `prazo_final < hoje` | **Sim** | `null` | AC-13 |
| `concluida` | Sim | `prazo_final < hoje` | **Não** (já finalizada) | `timestamp` | AC-9, AC-13 |
| `concluida` | Não (`null`) | — | **Não** | `timestamp` | AC-9, AC-13 |
| `cancelada` | Sim / Não | Qualquer | **Não** (cancelada) | `null` | AC-13 |

---

## Matriz de Elegibilidade de Projetos para Tarefas

| Recurso `tarefas` no Projeto | Status do Projeto | Permitido Criar Nova Tarefa? | Permitido Receber Transferência? | Permitido Editar/Concluir/Excluir Existentes? | Código HTTP na Violação |
|---|---|---|---|---|---|
| `true` | `planejamento` | **Sim** | **Sim** | **Sim** | — |
| `true` | `em_andamento` | **Sim** | **Sim** | **Sim** | — |
| `true` | `pausado` | **Sim** | **Sim** | **Sim** | — |
| `true` | `concluido` | **Não** | **Não** | **Sim** | HTTP 422 (`projeto_status_invalido_para_tarefas`) |
| `true` | `cancelado` | **Não** | **Não** | **Sim** | HTTP 422 (`projeto_status_invalido_para_tarefas`) |
| `true` | `arquivado` | **Não** | **Não** | **Sim** | HTTP 422 (`projeto_status_invalido_para_tarefas`) |
| `false` | Qualquer status | **Não** | **Não** | **Sim** | HTTP 422 (`projeto_sem_recurso_tarefas`) |
| Qualquer | Pertencente a outro Espaço | **Não** | **Não** | **Não** | HTTP 404 (anti-enumeração) |

---

## Casos de Borda e Erros
- **Data de início posterior ao prazo final:** Rejeição imediata com HTTP 422 (`prazo_anterior_a_data_inicio`).
- **Estimativa de horas inválida:** Rejeição com HTTP 422 se valor for negativo ou ultrapassar 9999.99 horas.
- **Título vazio ou maior que 150 caracteres:** Rejeição com HTTP 422 (`titulo_invalido`).
- **Descrição maior que 5000 caracteres:** Rejeição com HTTP 422 (`descricao_excede_limite`).
- **Tentativa de transferência para o mesmo projeto:** Rejeição com HTTP 422 (`transferencia_mesmo_projeto`).
- **Divisão por zero no percentual de conclusão:** Tratada retornando `0.0%` quando `total - canceladas == 0`.
- **Reenvio de requisição com Idempotency-Key diferente:** Cria novo registro normalmente; com mesma chave e payload diferente, retorna HTTP 409.

---

## Fora de Escopo (Vinculante)
- Subtarefas aninhadas e dependências entre tarefas.
- Épicos e histórias de usuário.
- Tarefas recorrentes periódicas automáticas.
- Apontamento efetivo de tempo / horas trabalhadas (timesheet).
- Notificações por e-mail ou disparos push de vencimento.
- Criação de branches, commits ou vínculos automáticos com provedores Git.
- Agentes de IA atribuídos à execução de tarefas.
- Telas de configuração individual de projeto ainda não implementadas.
- Criação antecipada de tabelas de módulos futuros.

---

## Rastreabilidade
- Product: `./product.md`
- Design: `./design.md`
- Domínio: `./domain.md`
- Tasks: `./tasks.md`
- ADR: `docs/architecture/adr/0013-modulo-tarefas-e-vinculo-projetos.md`
