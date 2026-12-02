---
name: design
description: Technical Design Doc da feature 0048 — Central de Prazos, Épicos e Reuniões do Espaço Trabalho.
alwaysApply: false
---

# Technical Design Doc — 0048-prazos-epicos-reunioes

> **Tier:** arquitetural · **Status:** aprovado
> **Autor:** Thalyson Wilker · **Data:** 2026-11-29
> Responde: **como** no nível de sistema.

## Links e artefatos
| Artefato                 | Onde                  | Link                        |
|--------------------------|-----------------------|-----------------------------|
| Spec · Product · Domínio | repositório           | `./spec.md` · `./product.md` · `./domain.md` · `./tasks.md` |
| ADR anterior             | repositório           | `docs/architecture/adr/0013-modulo-tarefas-e-vinculo-projetos.md` |

## Contexto da funcionalidade
A navegação do Espaço Trabalho possui itens desabilitados sob o grupo **Home**: `prazos`, `epicos` e `reunioes`. Com as entidades `projetos` e `tarefas` já modeladas e integradas, esta funcionalidade conecta a camada de prazos agregados (reaproveitando as tarefas existentes com filtros temporais consolidados), cria o suporte a **Épicos** para agrupamento tático de tarefas e introduz **Reuniões** para gestão de agenda e alinhamentos de equipe.

## Goals / Non-goals
**Goals**
- Modelar entidades `Epico` e `Reuniao` com validação de domínio e persistência relacional.
- Adicionar coluna opcional `epico_id` na tabela `tarefas` (com integridade e sem quebrar tarefas existentes).
- Endpoints REST FastAPI com paginação determinística, filtros e ordenação por data.
- 3 páginas integradas no painel web sob a Home do Espaço:
  - `/dashboard/espacos/[id]/prazos`
  - `/dashboard/espacos/[id]/epicos`
  - `/dashboard/espacos/[id]/reunioes`
- Fuso horário padrão `America/Sao_Paulo` para cálculos de vencimento e alertas de atraso.

**Non-goals**
- Integrações bidirecionais com ferramentas externas (Google Calendar, Jira, Zoom API).
- Subtarefas ou sub-épicos.

## Design proposto

### Diagrama de Relações de Entidades

```mermaid
erDiagram
    ESPACO ||--o{ PROJETO : "possui"
    ESPACO ||--o{ REUNIAO : "centraliza"
    PROJETO ||--o{ REUNIAO : "relaciona opcionalmente"
    PROJETO ||--o{ EPICO : "agrupa iniciativas"
    PROJETO ||--o{ TAREFA : "contem"
    EPICO ||--o{ TAREFA : "vincula opcionalmente"

    EPICO {
        uuid id PK
        uuid projeto_id FK
        string titulo
        text descricao
        string status
        date data_inicio
        date data_alvo
        datetime criado_em
        datetime atualizado_em
    }

    REUNIAO {
        uuid id PK
        uuid espaco_id FK
        uuid projeto_id FK "nullable"
        string criado_por_usuario_id
        string titulo
        datetime data_inicio
        datetime data_fim
        string link_url
        text pauta
        string status
        datetime criado_em
        datetime atualizado_em
    }

    TAREFA {
        uuid id PK
        uuid projeto_id FK
        uuid epico_id FK "nullable"
        string titulo
        date prazo_final
        string status
    }
```

## Cobertura dos 5 eixos

### 1. Tech stack
- Python 3.13 + FastAPI + SQLAlchemy 2.0 (ORM) + Alembic (migration `0006_prazos_epicos_reunioes`).
- Next.js 15 (App Router) + React 19 + Tailwind CSS + Lucide Icons + Radix UI Dialogs.

### 2. Arquitetura base
- Camadas DDD estritas: `domain/` (entidades `Epico`, `Reuniao`, value objects e portas), `application/` (casos de uso de listagem, criação, edição, alteração de status e exclusão), `infrastructure/` (modelos ORM e repositórios SQLAlchemy) e `interfaces/api/` (schemas Pydantic e rotas FastAPI).
- Isolamento multi-tenant: Todas as consultas validam permissão do usuário no Espaço. Recursos de outros Espaços retornam HTTP 404 neutro anti-enumeração.

### 3. Infra
- Migração Alembic `0006_prazos_epicos_reunioes` criando tabelas `epicos` e `reunioes`, e adicionando `epico_id` em `tarefas` com `ON DELETE SET NULL`.
- Índices: `ix_epicos_projeto_id`, `ix_reunioes_espaco_id_data_inicio`, `ix_tarefas_epico_id`.

### 4. Qualidade
- Bateria de testes automatizados: unitários de domínio e use cases, integração de repositório, E2E de rotas e testes de componentes web com Vitest.
- Quality gates: `ruff check`, `mypy src`, `oxlint`, `tsc --noEmit`.

### 5. Observabilidade
- Indicadores em tempo real na tela de Prazos (Atrasadas, Vencem hoje, Esta semana).
- Contadores de tarefas abertas/concluídas nos Épicos e separadores de status nas Reuniões.

## Mapa de dependências
- `neo.domain.projetos`: validação de projeto elegível via ACL.
- `neo.domain.tarefas`: consulta agregada para a visão de Prazos e vínculo opcional a Épicos.
- `neo.interfaces.api`: autenticação via Clerk e roteamento `/v1/espacos/{espaco_id}/...`.
