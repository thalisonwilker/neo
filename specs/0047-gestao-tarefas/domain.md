---
name: domain
description: Modelo de domínio e linguagem ubíqua da feature 0047 — Gestão de Tarefas.
alwaysApply: false
---

# Domain Model — 0047-gestao-tarefas

> **Bounded Context:** Tarefas · **Fronteiras externas:** Projetos (ACL) e Identidade (Espaço)

## Bounded Context
O contexto **Tarefas** é um subdomínio de suporte central (Supporting Subdomain) da execução diária do usuário no Espaço Trabalho. Ele depende diretamente do Bounded Context **Projetos** (que define as fronteiras e governança modular dos projetos) e consome sua infraestrutura via ACL (`LeitorDeProjetosParaTarefas`).

---

## Linguagem Ubíqua (Glossário da Funcionalidade)

| Termo | Significado | NÃO confundir com |
|---|---|---|
| **Tarefa** (`Tarefa`) | Unidade básica e executável de trabalho pertencente obrigatoriamente a um Projeto do Espaço selecionado. | Story/Card do Shortcut ou Task da CLI Git legada |
| **Projeto Vinculado** | O projeto proprietário da tarefa (`projeto_id`). O Espaço é derivado unicamente deste vínculo. | Espaço direto (tarefa não armazena `espaco_id` redundante) |
| **Projeto Elegível** | Projeto que pertence ao Espaço selecionado, possui o recurso `tarefas: true` e está em status ativo (`planejamento`, `em_andamento`, `pausado`). | Projetos concluídos, cancelados, arquivados ou sem o recurso |
| **Transferência de Tarefa** | Ação de mover uma tarefa existente de um projeto para outro projeto elegível pertencente ao mesmo Espaço. | Exclusão seguida de recriação de tarefa |
| **Status da Tarefa** (`StatusTarefa`) | Estado no ciclo de execução: `pendente` (padrão), `em_andamento`, `bloqueada`, `concluida`, `cancelada`. | Status do Projeto (`StatusProjeto`) |
| **Prioridade da Tarefa** (`PrioridadeTarefa`) | Grau de relevância da tarefa: `baixa`, `normal` (padrão), `alta`, `urgente`. | Prioridade do Projeto |
| **Data Efetiva de Conclusão** (`concluido_em`) | Timestamp auditável de quando a tarefa entrou no status `concluida`. | Prazo final (`prazo_final`), que é uma data limite planejada |
| **Tarefa Atrasada** | Tarefa não finalizada (`pendente`, `em_andamento` ou `bloqueada`) com `prazo_final` definido anterior à data civil atual (`prazo_final < hoje`) calculada no fuso horário `America/Sao_Paulo`. Tarefas sem prazo não são atrasadas. | Tarefa cancelada ou concluída após o prazo |
| **Percentual de Conclusão** | Métrica de progresso: `(concluidas / (total - canceladas)) * 100`. Caso `(total - canceladas) == 0`, o valor é `0.0%`. | Métrica de horas ou contagem bruta |
| **Idempotência de Criação** | Mecanismo que garante que requisições repetidas com a mesma `Idempotency-Key` e payload retornem a mesma entidade com `200 OK`, e conflitos com `409 Conflict`. | Operações normais não idempotentes |

---

## Entidades e Objetos de Valor

```text
Agregado Tarefa (Aggregate Root)
├── id: UUID (PK)
├── projeto_id: UUID (FK NOT NULL -> projetos.id)
├── criado_por_usuario_id: UUID (FK NOT NULL -> usuarios.id)
├── chave_idempotencia: str | None (1..128 caracteres)
├── hash_idempotencia: str | None (SHA-256 de 64 caracteres hex)
├── titulo: str (1..150 caracteres após trim)
├── descricao: str | None (até 5000 caracteres)
├── status: StatusTarefa (Enum: pendente | em_andamento | bloqueada | concluida | cancelada)
├── prioridade: PrioridadeTarefa (Enum: baixa | normal | alta | urgente)
├── data_inicio: date | None
├── prazo_final: date | None
├── estimativa_horas: Decimal | None (>= 0.00 e <= 9999.99, Numeric(6, 2))
├── concluido_em: datetime | None (com timezone)
├── criado_em: datetime (com timezone)
└── atualizado_em: datetime (com timezone)
```

### Invariantes do Agregado Tarefa
1. **Obrigatoriedade e Pertencimento do Projeto:** Toda tarefa deve possuir `projeto_id` válido. O projeto deve pertencer ao mesmo Espaço do usuário autenticado.
2. **Elegibilidade para Criação e Transferência:**
   - A criação de novas tarefas e o recebimento de transferências só são permitidos se o projeto possuir `tarefas: true` e status em `('planejamento', 'em_andamento', 'pausado')`.
   - Projetos com `tarefas: false` ou status `concluido`, `cancelado` ou `arquivado` rejeitam novas tarefas e transferências com erro HTTP 422.
3. **Preservação de Tarefas Existentes:**
   - Caso um projeto tenha o recurso `tarefas` desabilitado ou seu status alterado para `concluido`, `cancelado` ou `arquivado`, suas tarefas existentes continuam acessíveis para consulta, edição cadastral, transição de status e exclusão.
4. **Limites e Formatação de Campos:**
   - `titulo`: 1 a 150 caracteres após remoção de espaços nas extremidades.
   - `descricao`: texto opcional de até 5000 caracteres.
   - `estimativa_horas`: Decimal opcional `>= 0.00` e `<= 9999.99`.
5. **Consistência Temporal:**
   - Se `data_inicio` e `prazo_final` forem preenchidos, `prazo_final >= data_inicio`.
6. **Ciclo de Vida de `concluido_em`:**
   - Ao criar a tarefa já no status `concluida` ou ao alterar seu status para `concluida`, `concluido_em` recebe o timestamp atual (`now()`).
   - Ao alterar o status de `concluida` para qualquer outro status (`pendente`, `em_andamento`, `bloqueada`, `cancelada`), `concluido_em` é limpo (`None`).
   - Ao atualizar outros campos mantendo o status `concluida`, o valor original de `concluido_em` é preservado.

---

## Eventos de Domínio

| Evento (passado) | Disparado quando | Reação |
|---|---|---|
| `TarefaCriada` | Nova tarefa é cadastrada em um projeto elegível. | Indicadores do Espaço e do Projeto |
| `StatusTarefaAlterado` | O status é modificado (inline ou via edição). | Recalcula contadores e ajusta `concluido_em` |
| `TarefaTransferida` | Tarefa é transferida para outro projeto elegível do Espaço. | Atualiza indicadores do projeto de origem e de destino |
| `TarefaAtualizada` | Título, descrição, prazo, estimativa ou prioridade são alterados. | Atualiza visualização e `atualizado_em` |
| `TarefaExcluida` | Tarefa é removida definitivamente após confirmação. | Atualiza indicadores do Espaço e do Projeto |

---

## Relações com outros contextos e Portas

```text
[Identidade (Espaço)]
       ▲
       │ 1:N
[Projetos (Projeto)] ◄─── ACL (LeitorDeProjetosParaTarefas) ───┐
       ▲                                                      │
       │ 1:N                                                  │
[Tarefas (Tarefa)] ───────────────────────────────────────────┘
```

- **Porta `LeitorDeProjetosParaTarefas`:**
  - Consulta projeto por ID garantindo pertencimento ao `espaco_id`.
  - Valida elegibilidade (`tarefas: true` e status em `planejamento`, `em_andamento`, `pausado`).
- **Porta `RepositorioDeTarefas`:**
  - Métodos: `salvar`, `obter_por_id`, `listar_espaco`, `listar_projeto`, `obter_por_chave_idempotencia`, `obter_indicadores_espaco`, `obter_indicadores_projeto`, `excluir`.
