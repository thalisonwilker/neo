---
name: domain
description: Modelo de domínio da 0051 — Agendamento na Tarefa e leitura de Agenda entre Espaços. Puxe ao modelar ou nomear código da 0051.
alwaysApply: false
---

# Domain Model (DDD) — Calendário unificado

## Bounded Context
- **Tarefas** (core, existente) passa a ser dono do **Agendamento**.
- **Agenda** (supporting, novo) é um **modelo de leitura**: reúne Itens de agenda de Tarefas e Reuniões de
  todos os Espaços do Usuário. Não escreve nada.

## Linguagem ubíqua
| Termo | Definição | NÃO confundir com |
|---|---|---|
| Agendamento | Bloco opcional de uma Tarefa: dia, hora de início e de fim em que será feita | Prazo final; Reunião |
| Item de agenda | Entrada do calendário: Agendamento, Prazo final ou Reunião | Tarefa (uma Tarefa pode gerar dois itens) |
| Agenda | Conjunto dos Itens de agenda de um período, entre Espaços | Central de Prazos (só prazos, um Espaço) |
| Tarefa aberta | Tarefa `pendente`, `em_andamento` ou `bloqueada` | Tarefa não concluída (inclui canceladas) |

No código: `Agendamento`, `ItemDeAgenda`, `TipoItemDeAgenda`, `LeitorDeAgenda`.

## Agregados, entidades e value objects
- **Agregado `Tarefa`** (existente)
  - Value object novo: `Agendamento(data, inicio, fim)`, imutável.
  - **Invariantes:** no máximo um por Tarefa; os três campos juntos; `fim > inicio`; mesmo dia civil em
    `America/Sao_Paulo`; precisão de minuto.
  - Independe do status e do Prazo final: concluir ou transferir não o altera.
- **Agenda** não tem agregado. `ItemDeAgenda` é um objeto de leitura (`tipo`, `origem_id`, Espaço, título,
  início, fim, dia inteiro, status, atrasado, nome do Projeto).
  - **Invariantes:** só itens de Espaços do próprio Usuário; o período é devolvido por completo; Tarefas e
    Reuniões canceladas não geram item.

## Eventos de domínio
Nenhum nesta entrega. A sincronização com o Google Agenda deverá reavaliar isso, porque precisa saber o que
mudou e o que foi excluído.

## Relações com outros contextos
| Origem | Destino | Padrão |
|---|---|---|
| Tarefas | Agenda | leitura direta do esquema (ADR-0016) |
| Reuniões | Agenda | leitura direta do esquema (ADR-0016) |
| Identidade | Agenda | dono, nome e tipo dos Espaços |
| Agenda | Painel Web (Acesso) | Open Host Service: `/v1/agenda*` |
