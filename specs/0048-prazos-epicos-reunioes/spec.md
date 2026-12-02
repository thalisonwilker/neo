---
name: spec
description: Contrato da feature 0048 — Central de Prazos, Épicos e Reuniões do Espaço Trabalho.
alwaysApply: true
---

# Spec — 0048-prazos-epicos-reunioes

> **Fonte da verdade.** Status: aprovado
> Critérios de aceite em formato executável Given/When/Then.

## Resumo
Habilita as três páginas operacionais complementares na Home do Espaço Trabalho (`Prazos`, `Épicos` e `Reuniões`), oferecendo visualização consolidada de prazos por urgência, agrupamento tático de tarefas em épicos com barra de progresso, e agenda de reuniões com link de chamada e pauta.

---

## Critérios de aceite

### AC-1: Navegação contextual na Home do Espaço Trabalho
- **Dado** que um usuário autenticado acessa um Espaço do tipo Trabalho
- **Quando** o menu lateral contextual for renderizado
- **Então** os itens `Prazos` (`/dashboard/espacos/<id>/prazos`), `Épicos` (`/dashboard/espacos/<id>/epicos`) e `Reuniões` (`/dashboard/espacos/<id>/reunioes`) devem estar habilitados e navegáveis (sem o selo "Em breve").

### AC-2: Visão de Prazos — Consolidação de tarefas com filtros temporais
- **Dado** que o usuário acessa a rota `/dashboard/espacos/<id>/prazos`
- **Quando** a página carregar
- **Então** deve listar todas as tarefas do Espaço que possuam `prazo_final` definido, agrupadas ou filtráveis por período:
  - `Atrasadas` (prazo anterior a hoje no fuso `America/Sao_Paulo` e status não concluído/cancelado);
  - `Vencem hoje`;
  - `Esta semana`;
  - `Próximos 30 dias`.
- **E** permitir filtrar adicionalmente por Projeto vinculado e ordenar cronologicamente por prazo.

### AC-3: Visão de Prazos — Indicadores rápidos e alteração de status
- **Dado** que a página de Prazos está sendo exibida
- **Quando** os indicadores do cabeçalho forem renderizados
- **Então** deve exibir: Total com Prazo, Atrasadas, Vencem Hoje e Próximas da Semana
- **E** cada item da lista deve permitir alterar o status da tarefa diretamente (ex.: marcar como Concluída), atualizando os contadores imediatamente.

### AC-4: Épicos — Criação com projeto elegível vinculado
- **Dado** que o usuário está na página `/dashboard/espacos/<id>/epicos` e clica em "Novo Épico"
- **Quando** preenche Título (1 a 150 caracteres), seleciona um Projeto elegível do Espaço, preenche Descrição e Datas opcionais (`data_alvo >= data_inicio`) e confirma
- **Então** o sistema persiste o Épico com status `planejamento` por padrão e retorna HTTP 201 Created
- **E** impede criação com projeto inexistente, de outro Espaço ou inelegível (retornando HTTP 422 ou 404 neutro).

### AC-5: Épicos — Listagem com contagem de tarefas e progresso ponderado
- **Dado** que existem épicos cadastrados para projetos do Espaço
- **Quando** o usuário visualiza a lista em `/dashboard/espacos/<id>/epicos`
- **Então** cada card/linha de épico deve exibir: Título, Projeto vinculado, Status, Datas limites e Barra de progresso (%)
- **E** o percentual de conclusão deve ser calculado como: `(tarefas_concluidas / total_tarefas_do_epico) * 100`, exibindo `0.0%` se não houver tarefas vinculadas (excluindo canceladas do cálculo).

### AC-6: Épicos — Edição, status e exclusão com desvinculação segura
- **Dado** que um épico existe com tarefas a ele vinculadas
- **Quando** o usuário edita dados, altera seu status ou o exclui mediante diálogo de confirmação
- **Então** a exclusão do épico deve ser realizada com sucesso (HTTP 204 ou 200)
- **E** todas as tarefas vinculadas devem ter seu campo `epico_id` definido para `NULL` (`ON DELETE SET NULL`), sem excluir as tarefas subjacentes.

### AC-7: Reuniões — Criação com validação de datas e link de videochamada
- **Dado** que o usuário clica em "Nova Reunião" em `/dashboard/espacos/<id>/reunioes`
- **Quando** preenche Título (1 a 150 caracteres), Data/Hora de Início e Fim (`data_fim >= data_inicio`), Link opcional de videochamada e Projeto opcional
- **Então** o sistema valida o formato de URL do link (se fornecido) e persiste a Reunião com status `agendada` vinculada ao Espaço Trabalho selecionado.

### AC-8: Reuniões — Listagem segmentada em "Próximas" e "Histórico"
- **Dado** que existem reuniões cadastradas no Espaço
- **Quando** a página de Reuniões é carregada
- **Então** deve apresentar abas ou seções distintas:
  - `Próximas reuniões`: reuniões futuras ou em andamento com status `agendada`;
  - `Histórico / Realizadas`: reuniões passadas, marcadas como `realizada` ou `cancelada`.

### AC-9: Reuniões — Ação rápida de link e alternância para "Realizada"
- **Dado** uma reunião agendada na listagem
- **Quando** o usuário clica no botão "Acessar chamada"
- **Então** o link deve ser aberto com segurança em nova aba (`target="_blank" rel="noopener noreferrer"`)
- **E** o usuário deve poder marcar a reunião como "Realizada" com 1 clique direto na interface.

### AC-10: Vínculo opcional Tarefa ↔ Épico
- **Dado** que um projeto possui épicos cadastrados
- **Quando** o usuário cria ou edita uma Tarefa desse projeto
- **Então** deve ser exibido um seletor opcional "Épico", listando apenas os épicos pertencentes ao mesmo projeto selecionado.

### AC-11: Segurança e isolamento multi-tenant
- **Dado** uma requisição para listar, criar, editar ou excluir prazos, épicos ou reuniões
- **Quando** o token for ausente, inválido ou o Espaço pertencer a outro usuário
- **Então** a API deve responder com HTTP 401 (não autenticado), 403 (não autorizado) ou 404 neutro anti-enumeração (Espaço/Projeto inexistente ou de terceiros).

### AC-12: Qualidade e cobertura de testes
- **Dado** a suíte de testes de backend e frontend
- **Quando** os quality gates forem executados
- **Então** todos os testes unitários, de integração, E2E e componentes web devem passar com 100% de sucesso e cobertura superior a 90%, sem regressões.

---

## Matriz de decisão

| Entidade | Ação | Condição | Status HTTP | Resultado | AC |
|---|---|---|---|---|---|
| Épico | Criar | Projeto inexistente ou outro Espaço | 404 | Não cria, erro neutro | AC-4, AC-11 |
| Épico | Criar | `data_alvo < data_inicio` | 422 | Rejeitado por inconsistência de datas | AC-4 |
| Épico | Excluir | Possui 5 tarefas vinculadas | 200/204 | Épico removido, 5 tarefas com `epico_id = NULL` | AC-6 |
| Reunião | Criar | `data_fim < data_inicio` | 422 | Rejeitado por horário inválido | AC-7 |
| Reunião | Criar | Link com formato inválido | 422 | Rejeitado formato de URL | AC-7 |
| Reunião | Atualizar | Marcar como realizada | 200 | Status atualizado para `realizada` | AC-9 |

---

## Casos de borda e erros
- **Espaço sem tarefas com prazo:** A página de Prazos deve exibir empty state educativo incentivando a definição de prazos nas tarefas.
- **Projeto sem épicos:** O seletor de épicos no modal de tarefa fica desabilitado com indicação "(Nenhum épico cadastrado)".
- **Reunião sem link:** O botão de chamada não é renderizado ou fica desabilitado com tooltip indicativo.

---

## Fora de escopo
- Sincronização externa com calendários (Google Calendar / Microsoft 365).
- Webhooks de notificação de reuniões.
- Criação de dependências estritas entre épicos.
