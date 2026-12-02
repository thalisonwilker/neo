---
name: tasks
description: Decomposição e gates da 0051 — calendário unificado. Puxe ao implementar.
alwaysApply: false
---

# Tasks — Calendário unificado

> [spec](./spec.md) · [design](./design.md) · [domain](./domain.md) ·
> [ADR-0016](../../docs/architecture/adr/0016-agendamento-e-leitura-de-agenda.md)

**Antes da task 1:** versionar o trabalho ainda sem commit (features 0047 a 0050), para que a 0051 tenha um
diff próprio.

## Plano
Comandos `pytest` rodam na raiz; `vitest`, dentro de `web/`.

### Fase 1 — Prazos e Agendamento
| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 1 | Consulta própria de Prazos: sem corte, só abertas, semana até sábado | AC-19, AC-20 | — | `uv run pytest tests/unit/application/test_prazos_use_cases.py tests/integration/test_prazos_epicos_reunioes_repo.py tests/e2e/test_api_prazos_epicos_reunioes.py` | todo |
| 2 | Value object `Agendamento`, repositório e migration `0009_agendamento_tarefa` | AC-1, AC-2, AC-4 | — | `uv run pytest tests/unit/domain/test_tarefas.py tests/integration/test_tarefas_repo.py` e upgrade/downgrade em PostgreSQL | todo |
| 3 | API de Tarefa: campo `agendamento`, `PUT` sem o campo preserva, idempotência | AC-1, AC-2 | 2 | `uv run pytest tests/e2e/test_api_tarefas.py` | todo |
| 4 | Formulários de Tarefa com Agendamento e aviso de dia após o prazo | AC-1, AC-3 | 3 | `npx vitest run src/features/tarefas` | todo |

### Fase 2 — Agenda, visão Mês e dados reais
| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 5 | `domain/agenda`, porta `LeitorDeAgenda` e consultas com filtro de dono e fuso | AC-5, AC-6, AC-23 | 2 | `uv run pytest tests/unit/domain/test_agenda.py tests/integration/test_agenda_repo.py` | todo |
| 6 | `GET /v1/agenda` e `/v1/agenda/resumo` | AC-5, AC-11, AC-12, AC-21, AC-23 | 5 | `uv run pytest tests/unit/application/test_agenda_use_cases.py tests/e2e/test_api_agenda.py` | todo |
| 7 | `features/agenda`: funções puras de grade, distribuição e fuso; cliente da API | AC-6, AC-7 | 6 | `npx vitest run src/features/agenda` | todo |
| 8 | Visão Mês no Início, com "+N", carregamento, erro e teclado | AC-5, AC-7, AC-8, AC-15, AC-22 | 7 | `npx vitest run src/features/agenda src/features/home` | todo |
| 9 | Contadores, "Próximas tarefas" e legenda dos Espaços | AC-11, AC-12, AC-13, AC-15 | 6 | `npx vitest run src/features/home` | todo |
| 10 | Abrir e editar Tarefa e Reunião pelo calendário; modais de Reunião em `America/Sao_Paulo` | AC-10 | 8 | `npx vitest run src/features/agenda src/features/reunioes` | todo |

### Fase 3 — Semana, Dia e criação rápida
| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 11 | Visões Semana e Dia, com sobreposição e faixa "dia inteiro" | AC-7, AC-9, AC-22 | 8 | `npx vitest run src/features/agenda` | todo |
| 12 | Criação rápida com seletor de Espaço e valores iniciais | AC-16, AC-17, AC-18 | 4, 11 | `npx vitest run src/features/agenda src/features/tarefas` | todo |

### Fase 4 — Painel dos Espaços e fechamento
| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|---|---|---|---|---|
| 13 | "Em andamento e para hoje" e "Agenda" no painel do Espaço | AC-14, AC-15 | 6 | `npx vitest run src/features/espacos` | todo |
| 14 | Atualizar specs 0038, 0047 e 0048; gates completos; conferência em 375 px e 1440 px | AC-4, AC-22 | 1 a 13 | gates de [TESTING](../../docs/engineering/TESTING.md), incluindo os do painel | todo |

## Plano de teste
- Unidade: invariantes do `Agendamento`, matriz de decisão da spec, períodos dos contadores, ordem das próximas.
- Integração: isolamento entre usuários, mais de 100 tarefas, Reuniões nos limites do dia, migration.
- Aceite: um teste por AC, com o ID no nome (API em `tests/e2e/`, painel em `web/src/features/`).

## Divergências (SPEC_DEVIATION)
Nenhuma até agora.

## Checklist de Definition of Done
- [ ] Todos os AC verdes pelo gate executável
- [ ] Cobertura mínima atingida e anexada ao PR
- [ ] Análise estática limpa
- [ ] Nenhum `SPEC_DEVIATION` pendente
- [ ] ADR, glossário e context-map fiéis ao construído
- [ ] Spec reflete o que foi construído
- [ ] `docs/STATE.md` atualizado
