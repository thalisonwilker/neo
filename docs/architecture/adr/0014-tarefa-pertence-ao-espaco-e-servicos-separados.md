---
name: adr-0014
description: Tarefa passa a pertencer ao Espaço (projeto opcional por tipo de Espaço) e API/web viram serviços independentes em containers.
alwaysApply: false
---

# ADR-0014: Tarefa pertence ao Espaço; API e painel como serviços separados

- **Status:** aceito (substitui a decisão "sem `espaco_id` na Tarefa" do [ADR-0013](0013-modulo-tarefas-e-vinculo-projetos.md))
- **Data:** 2026-12-01
- **Decisores:** Thalyson Wilker (mantenedor do Neo)

## Contexto
O Neo deve centralizar tarefas de trabalho, pessoais, estudos e hobbies. Estudos e Hobbies não têm Projetos; Pessoal e Trabalho têm. No ADR-0013 a Tarefa só existia dentro de um Projeto (o Espaço era derivado por `JOIN`). Além disso, API e painel eram executados juntos de forma ad hoc.

## Decisão
1. `tarefas.espaco_id` (NOT NULL, FK `espacos`, `ON DELETE CASCADE`) e `tarefas.projeto_id` nulo. Migration `0007_tarefas_avulsas` faz backfill de `espaco_id` via projeto. Idempotência passa a ser `UNIQUE (espaco_id, chave_idempotencia)`.
2. Regra por tipo de Espaço (dono: `neo.domain.projetos`): `trabalho` e `pessoal` têm Projetos e exigem `projeto_id` na Tarefa; `estudos` e `hobbies` têm Tarefas **avulsas** e rejeitam `projeto_id` (422).
3. Prazos valem para os quatro tipos de Espaço (consulta por `espaco_id`); Épicos e Reuniões seguem exclusivos do Espaço Trabalho.
4. Fica de fora um Espaço de finanças pessoais (não há tipo de Espaço para isso). Orçamentos de projetos, incluindo o recurso "Controle financeiro" do Projeto e o grupo "Orçamentos" do Espaço Trabalho, são parte do produto e permanecem.
5. Serviços: `Dockerfile.api` (FastAPI, aplica `alembic upgrade head` no start via `docker/api/entrypoint.sh`), `web/Dockerfile` (Next.js standalone, `NEXT_PUBLIC_NEO_API_URL` no build) e `postgres`, orquestrados por `docker-compose.yml`. A única ligação entre API e painel é HTTP + CORS + Clerk.

## Consequências
- Consultas de Tarefa deixam de depender de `JOIN projetos`; índices por `(espaco_id, status)`.
- Downgrade da `0007` apaga Tarefas avulsas (não cabem no esquema antigo).
- `NEXT_PUBLIC_NEO_API_URL` é fixada no build do painel: mudar a URL exige rebuild da imagem web.
