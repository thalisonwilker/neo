---
name: design
description: Design técnico da 0051 — armazenamento do Agendamento, leitura de agenda entre Espaços, calendário no Início e correção de Prazos. Puxe ao implementar ou revisar a 0051.
alwaysApply: false
---

# Technical Design Doc — Calendário unificado

> **Tier:** arquitetural · **Status:** aprovado (2026-12-02)
> **Autor:** agente de IA com Thalyson Wilker · **Revisor:** Thalyson Wilker · **Data:** 2026-12-02
> Contrato: [spec.md](./spec.md). [domain.md](./domain.md) · [tasks.md](./tasks.md) · [ADR-0016](../../docs/architecture/adr/0016-agendamento-e-leitura-de-agenda.md).

## Contexto
Tarefas, Reuniões e Prazos só são lidos por Espaço. O calendário do Início não consulta nada. A Tarefa tem
datas sem horário. A Central de Prazos lê uma única página de 100 tarefas.

## Goals / Non-goals
**Goals:** guardar o Agendamento; ler a agenda de todos os Espaços do Usuário sem corte; calendário Mês,
Semana e Dia; corrigir Prazos.

**Non-goals:** tudo o que está em "Fora de escopo" na spec, inclusive qualquer código de integração com o Google.

## Design proposto

```text
Painel (Início e painel do Espaço)
   │  GET /v1/agenda            GET /v1/agenda/resumo         POST/PUT de Tarefa e Reunião (existentes)
   ▼
interfaces/api ─► application/agenda ─► domain/agenda (porta LeitorDeAgenda) ◄─ infrastructure/db
                                                                                  tarefas · reunioes · espacos
```

### Modelo de dados
Migration `0009_agendamento_tarefa`, em `tarefas`:

| Coluna | Tipo | Regra |
|---|---|---|
| `agendamento_data` | `DATE` nulo | as três preenchidas ou as três nulas |
| `agendamento_inicio` | `TIME` nulo | precisão de minuto |
| `agendamento_fim` | `TIME` nulo | maior que o início |

- `CHECK` para as duas regras e índice `(espaco_id, agendamento_data)`.
- Hora civil de `America/Sao_Paulo`, sem fuso no banco, como as demais datas da Tarefa.
- No domínio, value object `Agendamento(data, inicio, fim)` no agregado Tarefa.
- Downgrade remove as colunas e **perde os Agendamentos**.

### Contrato da Tarefa
- Criação, edição e resposta ganham `agendamento: { data, inicio, fim } | null`.
- Na edição (`PUT`), campo **ausente preserva** o Agendamento e `null` remove. Assim um cliente que não
  conhece o campo não o apaga.
- O hash de idempotência só inclui o Agendamento quando ele existe, para não invalidar chaves já gravadas.

### Leitura de agenda
Modelo de leitura, sem agregado e sem escrita. Um caso de uso por endpoint em `application/agenda/`.

| Endpoint | Parâmetros | Resposta |
|---|---|---|
| `GET /v1/agenda` | `de`, `ate` (datas, inclusivas, no máximo 62 dias); `espaco_id` opcional | todos os itens do período, sem paginação |
| `GET /v1/agenda/resumo` | `espaco_id` opcional | contadores, até 10 próximas tarefas, totais por Espaço, "em andamento e para hoje" e os próximos 5 itens |

Item de agenda: `tipo` (`agendamento`, `prazo`, `reuniao`), `origem_id`, `espaco` (`id`, `nome`, `tipo`),
`titulo`, `inicio`, `fim`, `dia_inteiro`, `status`, `atrasado`, `projeto_nome`.

- O dono é filtrado **na própria consulta** (junção com `espacos` pelo usuário), nunca depois.
- `espaco_id` de outro usuário ou inexistente: 404 neutro. Período inválido ou maior que 62 dias: 422.
- Reuniões entram quando **se sobrepõem** ao período; os limites dos dias são convertidos de
  `America/Sao_Paulo` para UTC antes da consulta.
- Contadores usam contagem no banco (`COUNT(DISTINCT id)`), então "Este ano" não carrega as tarefas.
- A cor vem do tipo do Espaço, resolvida no painel como hoje.

### Painel
- `web/src/features/agenda/`: funções puras (grade, distribuição de itens por dia, sobreposição, fuso),
  cliente da API e as visões Mês, Semana e Dia. Reaproveita `gradeDoMes`.
- A visão e a data de referência ficam no estado da página; a visão inicial é Mês.
- Depois de criar ou editar, o painel refaz as duas consultas. Sem cache novo.
- **Edição pelo calendário:** busca o registro pelo endpoint por id e abre os modais existentes de Tarefa e
  Reunião.
- **Criação rápida:** seletor de Espaço na frente do formulário de Nova Tarefa existente, que passa a aceitar
  Prazo final e Agendamento iniciais.
- **Fuso:** os modais de Reunião hoje convertem usando o fuso do navegador. Passam a usar
  `America/Sao_Paulo`, para o horário editado ser o mesmo que aparece no calendário.

### Central de Prazos
O repositório ganha uma consulta própria, sem paginação: tarefas abertas do Espaço com
`prazo_final <= hoje + 30 dias`. `total_com_prazo` passa a ser uma contagem. A semana termina no sábado.
O formato da resposta não muda.

## Cobertura dos 5 eixos

### 1. Tech stack
Sem linguagem, serviço ou dependência nova.

### 2. Arquitetura base
`domain/agenda/` define os itens e a porta de leitura; `infrastructure/db/` a implementa sobre as tabelas de
Tarefas, Reuniões e Identidade. É a primeira leitura que **atravessa contextos e Espaços**; os contextos de
origem continuam donos da escrita. Vira o ADR-0016.

### 3. Infra
Só a migration. A API já aplica `alembic upgrade head` ao subir no container. Reversão: voltar o código e
rodar o downgrade, com a perda de Agendamentos citada acima.

### 4. Qualidade
| Nível | Cobre |
|---|---|
| Unidade | value object, regras do que aparece (matriz da spec), períodos dos contadores, ordem das próximas |
| Integração | consultas de agenda e de Prazos, isolamento entre usuários, mais de 100 tarefas, limites de fuso |
| API (e2e) | 401, 404, 422, `PUT` sem o campo, replay de idempotência |
| Painel (Vitest) | três visões, navegação, sobreposição, estados de erro e carregamento, teclado, fuso do navegador diferente |
| Manual | upgrade e downgrade em PostgreSQL; conferência em 375 px e 1440 px |

### 5. Observabilidade
Log por consulta de agenda com período, quantidade de itens e duração, sem títulos. Meta proposta: resposta
abaixo de 500 ms (p95) local com 1.000 tarefas.

## Mapa de dependências
| Dependência | Tipo | Descrição | Principais métodos / endpoints |
|---|---|---|---|
| Tarefas | contexto interno | origem de Agendamentos e Prazos | `/v1/espacos/{id}/tarefas*` |
| Reuniões | contexto interno | origem das Reuniões | `/v1/espacos/{id}/reunioes*` |
| Identidade | contexto interno | dono, nome e tipo dos Espaços | tabela `espacos` |
| Projetos | contexto interno | Projetos elegíveis na criação rápida | `/tarefas/projetos-elegiveis` |

## Solução
| # | Bloco | Descrição | Status |
|---|---|---|---|
| 1 | Agendamento | domínio, migration, API de Tarefa e formulários | definido |
| 2 | Prazos | consulta sem corte e só com abertas | definido |
| 3 | API de agenda | dois endpoints de leitura | definido |
| 4 | Calendário | três visões no Início, com edição | definido |
| 5 | Resumos | contadores, próximas, Espaços e painel do Espaço | definido |
| 6 | Criação rápida | seletor de Espaço e valores iniciais | definido |

## Alternativas consideradas

| Decisão | Escolhida | Descartada | Por quê |
|---|---|---|---|
| Agendamento | três colunas em `tarefas` | tabela `agendamentos` | a spec permite um por Tarefa; tabela exigiria junção sem ganho agora |
| Hora | data e hora civis | `timestamptz` de início e fim | mesmo padrão das datas da Tarefa; o bloco não atravessa o dia |
| Leitura | endpoints próprios de agenda | painel consultar cada Espaço | várias chamadas, regras duplicadas no navegador e paginação limitando o resultado |
| Calendário | componentes próprios | biblioteca de calendário | sem dependência nova e controle do tema e da acessibilidade; em troca, o desenho de sobreposição é nosso |

## Trade-offs e consequências
- Permitir mais de um bloco por Tarefa no futuro exigirá migrar para tabela própria.
- A leitura de agenda conhece o esquema de três contextos; mudanças neles precisam considerar a agenda.
- Calendário próprio custa mais código e testes, principalmente em Semana e Dia.

## Preparação para o Google Agenda (informativo)
Nada é construído agora. Ficam para a próxima spec:
- A exclusão de Tarefa e Reunião é física; a sincronização bidirecional precisará registrar exclusões.
- Uma Tarefa pode gerar dois itens (Agendamento e Prazo); falta decidir se viram dois eventos.
- Vínculo com o evento externo, conflitos, recorrência e Compromisso avulso.

## Riscos
| Risco | Descrição | Prob. × Impacto | Ações / mitigações |
|---|---|---|---|
| Base sem commit | as features 0047 a 0050 não estão versionadas | alta × alto | commitar antes de implementar |
| Erro de fuso | itens caindo no dia vizinho | média × alto | funções puras testadas com outros fusos |
| Semana e Dia | sobreposição e telas estreitas | média × médio | entregar Mês antes; testar em 375 px |
| Testes antigos | 0038 e 0048 afirmam o comportamento que muda | alta × baixo | atualizar specs e testes na mesma tarefa |

## Roadmap da feature
| Fase | Entrega | Depende de |
|---|---|---|
| 1 | Correção de Prazos e Agendamento | commit da base |
| 2 | API de agenda, visão Mês, contadores e próximas | 1 |
| 3 | Visões Semana e Dia e criação rápida | 2 |
| 4 | Painel de cada Espaço | 2 |

## Questões em aberto
Nenhuma. As escolhas da tabela de alternativas foram aprovadas em 2026-12-02.
