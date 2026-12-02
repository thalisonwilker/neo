---
name: adr-0016
description: Agendamento como bloco único em colunas da Tarefa e Agenda como modelo de leitura que atravessa contextos e Espaços.
alwaysApply: false
---

# ADR-0016: Agendamento na Tarefa e Agenda como modelo de leitura

- **Status:** aceito
- **Data:** 2026-12-02
- **Decisores:** Thalyson Wilker (mantenedor do Neo)

## Contexto
O Neo precisa mostrar, num só calendário, o que o Usuário tem para fazer em todos os Espaços. A Tarefa só
tinha datas, e toda leitura era por Espaço. Depois virá a sincronização bidirecional com o Google Agenda.
Design: [0051](../../../specs/0051-calendario-unificado/design.md).

## Decisão
1. A Tarefa tem **no máximo um Agendamento**, em três colunas (`agendamento_data`, `agendamento_inicio`,
   `agendamento_fim`), em hora civil de `America/Sao_Paulo`.
2. Criamos a **Agenda** como modelo de leitura (`domain/agenda`, porta `LeitorDeAgenda`) que consulta
   diretamente as tabelas de Tarefas, Reuniões e Espaços, filtrando pelo dono na consulta. A escrita continua
   nos contextos de origem.
3. A Agenda é exposta em `GET /v1/agenda` e `GET /v1/agenda/resumo`, fora do prefixo de um Espaço.
4. O calendário usa componentes próprios, sem biblioteca nova.

**Descartado:** tabela `agendamentos` (sem ganho com um bloco por Tarefa); `timestamptz` (o bloco não
atravessa o dia); o painel consultar cada Espaço (várias chamadas e regras duplicadas no navegador);
biblioteca de calendário (dependência e menor controle de tema e acessibilidade).

## Consequências
- **+** Uma consulta cobre todos os Espaços, sem corte por paginação.
- **+** Um só lugar define o que aparece no calendário, reutilizável pela sincronização externa.
- **−** Vários blocos por Tarefa exigirão migrar para tabela própria.
- **−** A Agenda depende do esquema de três contextos; mudanças neles precisam considerá-la.
- **−** O downgrade da migration apaga os Agendamentos.
