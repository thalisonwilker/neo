---
name: domain
description: Modelo DDD da feature 0048 — Central de Prazos, Épicos e Reuniões do Espaço Trabalho.
alwaysApply: false
---

# Domain Model (DDD) — 0048-prazos-epicos-reunioes

> Responde: qual a **linguagem** e o **modelo** do negócio.
> DDD tático dentro do bounded context. Termos aqui devem aparecer iguais no código.

## Bounded Context
- **Prazos:** Visão de Projeção / Consulta transversal (Supporting) alimentada pelas tarefas de projetos do Espaço.
- **Épicos:** Agregado de planejamento tático (Core/Supporting) associado a Projetos e vinculado a Tarefas.
- **Reuniões:** Agregado de alinhamento e agenda (Supporting) vinculado ao Espaço e opcionalmente a Projetos.

## Linguagem ubíqua
| Termo | Definição | NÃO confundir com |
|---|---|---|
| **Épico** | Iniciativa ou marco macro de entrega vinculado a um Projeto, agrupando tarefas para medir progresso global | **Projeto** (o projeto é o container maior com regras de configuração e membros) |
| **Reunião** | Encontro síncrono registrado no Espaço Trabalho com data/hora, link e pauta | **Tarefa** (reunião tem participantes, link e pauta, enquanto tarefa é uma ação executável) |
| **Prazo** | Data limite ou vencimento de uma tarefa ou marco de projeto | **Estimativa de horas** (prazo é uma data civil no calendário) |
| **Status do Épico** | Ciclo de vida: `planejamento`, `em_andamento`, `concluido`, `cancelado` | **Status da Tarefa** (`bloqueada` não se aplica ao épico na v1) |
| **Status da Reunião** | Ciclo de vida: `agendada`, `realizada`, `cancelada` | **Status do Épico** |

## Agregados, entidades e value objects

### 1. Agregado `Epico` (raiz: `Epico`)
- **Entidade raiz:** `Epico`
  - `id: UUID`
  - `projeto_id: UUID` (FK obrigatória, projeto ativo e elegível)
  - `titulo: TituloEpico` (1 a 150 caracteres não-vazios)
  - `descricao: Optional[str]` (até 5000 caracteres)
  - `status: StatusEpico` (`planejamento`, `em_andamento`, `concluido`, `cancelado`)
  - `data_inicio: Optional[date]`
  - `data_alvo: Optional[date]` (deve ser `>= data_inicio` se ambos existirem)
  - `criado_em: datetime`
  - `atualizado_em: datetime`
- **Invariantes:**
  - Todo épico pertence obrigatoriamente a um Projeto elegível do Espaço.
  - Título obrigatório entre 1 e 150 caracteres.
  - Se data de início e data alvo forem fornecidas, a data alvo não pode ser anterior à data de início.

### 2. Agregado `Reuniao` (raiz: `Reuniao`)
- **Entidade raiz:** `Reuniao`
  - `id: UUID`
  - `espaco_id: UUID` (FK obrigatória)
  - `projeto_id: Optional[UUID]` (FK opcional para associar a um projeto específico)
  - `criado_por_usuario_id: str`
  - `titulo: TituloReuniao` (1 a 150 caracteres não-vazios)
  - `data_inicio: datetime` (timestamp com timezone)
  - `data_fim: datetime` (timestamp com timezone, `>= data_inicio`)
  - `link_url: Optional[str]` (URL válida de chamada, ex: Google Meet, Zoom, Teams)
  - `pauta: Optional[str]` (anotações e pauta em Markdown, até 5000 caracteres)
  - `status: StatusReuniao` (`agendada`, `realizada`, `cancelada`)
  - `criado_em: datetime`
  - `atualizado_em: datetime`
- **Invariantes:**
  - Toda reunião pertence a um Espaço válido.
  - Se `projeto_id` for informado, o projeto deve pertencer ao mesmo Espaço.
  - `data_fim` não pode ser anterior a `data_inicio`.
  - Transição de status válida: de `agendada` para `realizada` ou `cancelada`; reuniões realizadas/canceladas podem ser reabertas para `agendada`.

### 3. Vínculo de Tarefas com Épico
- A entidade `Tarefa` ganha o campo opcional `epico_id: Optional[UUID]`.
- Se informado, o épico deve pertencer ao mesmo projeto da tarefa.

## Relações com outros contextos
- `Projetos → Épicos`: Projeto é o agregador pai do Épico.
- `Épicos → Tarefas`: Relação 1:N opcional. A exclusão de um épico desvincula as tarefas (`ON DELETE SET NULL`) sem excluí-las.
- `Espaços → Reuniões`: O Espaço é o container de isolamento multi-tenant das Reuniões.
