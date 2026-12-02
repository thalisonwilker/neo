---
name: spec
description: Contrato da feature 0049 — fluxos completos por tipo de Espaço (Projetos em Trabalho/Pessoal, Tarefas avulsas em Estudos/Hobbies) e API/web como serviços separados.
alwaysApply: true
---

# Spec — 0049-espacos-completos-e-servicos-separados

> **Fonte da verdade.** Status: aprovado (tier arquitetural; decisão no [ADR-0014](../../docs/architecture/adr/0014-tarefa-pertence-ao-espaco-e-servicos-separados.md))

## Resumo
Fecha a primeira parte do Neo como centralizador de tarefas: criação de Espaços (Trabalho, Pessoal, Estudos, Hobbies), Projetos nos Espaços Trabalho e Pessoal, Tarefas nos quatro tipos, e execução de API e painel como serviços independentes.

## Critérios de aceite
- **AC-1:** Dado um Espaço Pessoal, quando crio um Projeto e uma Tarefa com `projeto_id`, então ambos são criados (201); sem `projeto_id` a Tarefa é rejeitada (422). *(tests/e2e/test_api_tarefas_por_tipo_espaco.py)*
- **AC-2:** Dado um Espaço Estudos ou Hobbies, quando crio Tarefa sem projeto, então é criada com `projeto_id` nulo, lista/indicadores/status funcionam, e criar Projeto retorna 422 `tipo_espaco_nao_suportado`.
- **AC-3:** Dado um Espaço Estudos/Hobbies, quando envio `projeto_id`, então 422; a idempotência (`Idempotency-Key`) vale por Espaço (201, 200 no replay, 409 em payload diferente).
- **AC-4:** A navegação do painel: Pessoal = Home (Dashboard, Tarefas) + Projetos; Estudos/Hobbies = Home (Dashboard, Tarefas); Trabalho mantém "Orçamentos" (orçamentos de projetos). *(web/src/features/espacos/navegacao.test.ts)*
- **AC-5:** O modal de Nova Tarefa só exige projeto em Trabalho/Pessoal; filtro por projeto e "Transferir" só aparecem nesses tipos.
- **AC-6:** A migration `0007` preenche `espaco_id` das Tarefas existentes, aceita `projeto_id` nulo e faz downgrade (verificado em PostgreSQL 17 e SQLite).
- **AC-7:** `docker compose` define `postgres`, `api` e `web` separados; a API aplica migrations no start, responde `/health` e libera CORS apenas para `NEO_API_CORS_ORIGINS`.
- **AC-8:** Dado um Espaço Pessoal, Estudos ou Hobbies, quando consulto `GET /v1/espacos/{id}/prazos`, então recebo as tarefas com prazo agrupadas por urgência (atrasadas, hoje, semana, 30 dias); o painel exibe "Prazos" na Home desses Espaços e oculta o filtro por projeto onde não há Projetos.
- **AC-9:** `GET /v1/espacos/{id}/tarefas/projetos-elegiveis` lista os projetos que aceitam tarefas em Trabalho/Pessoal e retorna `[]` em Estudos/Hobbies (endpoint que o painel já chamava e não existia na API).

## Fora de escopo
Espaço de finanças pessoais; Épicos e Reuniões em Pessoal/Estudos/Hobbies; remoção da CLI `neo fin`; deploy em nuvem.
