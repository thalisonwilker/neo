---
name: design
description: Technical Design Doc da feature 0047 — arquitetura, 5 eixos, banco de dados e contratos de API de Tarefas.
alwaysApply: false
---

# Technical Design Doc — 0047-gestao-tarefas

> **Tier:** arquitetural · **Status:** aprovado  
> **Autor:** Thalyson Wilker · **Data:** 2026-11-29  
> Responde: **como** no nível de sistema. Obrigatório no tier arquitetural.

## Links e artefatos

| Artefato | Onde | Link |
|---|---|---|
| Spec · Product · Domínio | repositório | `./spec.md` · `./product.md` · `./domain.md` |
| Tasks & Gates | repositório | `./tasks.md` |
| Bounded Contexts & Context Map | arquitetura | `docs/architecture/context-map.md` |
| ADR Relacionado | arquitetura | `docs/architecture/adr/0013-modulo-tarefas-e-vinculo-projetos.md` |

---

## Contexto da funcionalidade
A gestão de tarefas operacionais fecha o elo entre o planejamento estruturado de projetos (features 0044, 0045 e 0046) e a execução diária do usuário.
A feature 0047:
- Habilita a navegação **Home → Tarefas** (`/dashboard/espacos/<id>/tarefas`);
- Ativa o botão de atalho em **Todos os Projetos** (`/dashboard/espacos/<id>/tarefas?projeto_id=<id>`);
- Cria a aba de tarefas na **Visão Geral do Projeto** (sem links para telas de configuração individual de projeto inexistentes);
- Consolida os indicadores reais e percentuais de progresso em todo o Espaço Trabalho;
- Suporta transferência segura de tarefas entre projetos elegíveis do mesmo Espaço.

---

## Cobertura dos 5 eixos

### 1. Tech stack
- **Backend:** Python >= 3.13, FastAPI, SQLAlchemy 2.0 (async/sync), Alembic, Pydantic v2.
- **Banco de dados:** PostgreSQL (produção) / SQLite (testes/desenvolvimento local).
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Radix UI / Shadcn UI components.
- **Bibliotecas auxiliares:** `zoneinfo` para manipulação de fuso horário `America/Sao_Paulo`.

### 2. Arquitetura base (DDD em Camadas)
Estrutura estrita respeitando a regra `interfaces → application → domain ← infrastructure`:

```text
src/neo/
├── domain/tarefas/
│   ├── entities.py          # Entidade Tarefa com invariantes e auditoria temporal
│   ├── value_objects.py     # StatusTarefa, PrioridadeTarefa
│   ├── errors.py            # Erros de domínio especializados
│   └── ports.py             # RepositorioDeTarefas, LeitorDeProjetosParaTarefas
├── application/tarefas/
│   ├── dtos.py              # DTOs de entrada e saída
│   ├── criar_tarefa.py      # Caso de uso com suporte a Idempotency-Key
│   ├── listar_tarefas.py    # Listagem paginada e filtros compostos
│   ├── obter_tarefa.py      # Busca detalhada
│   ├── editar_tarefa.py     # Atualização cadastral preservando concluido_em
│   ├── alterar_status.py    # Transição de status e gravação/limpeza de concluido_em
│   ├── transferir_tarefa.py # Transferência entre projetos elegíveis
│   ├── excluir_tarefa.py    # Exclusão física
│   └── obter_indicadores.py # Agregação estatística no fuso America/Sao_Paulo
├── infrastructure/db/
│   ├── models.py            # TarefaORM com relacionamentos e constraints
│   ├── migrations/versions/0005_gestao_tarefas.py # Migração Alembic
│   └── repositories/tarefas_repo.py # Repositório SQLAlchemy com queries otimizadas
└── interfaces/api/v1/
    └── rotas_tarefas.py     # Endpoints REST e injeção de dependências
```

### 3. Infraestrutura & Banco de Dados

#### Schema da Tabela `tarefas` (Migração 0005)
```sql
CREATE TABLE tarefas (
    id UUID PRIMARY KEY,
    projeto_id UUID NOT NULL REFERENCES projetos(id) ON DELETE CASCADE,
    criado_por_usuario_id UUID NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    chave_idempotencia VARCHAR(128) NULL,
    hash_idempotencia VARCHAR(64) NULL,
    titulo VARCHAR(150) NOT NULL,
    descricao TEXT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pendente',
    prioridade VARCHAR(20) NOT NULL DEFAULT 'normal',
    data_inicio DATE NULL,
    prazo_final DATE NULL,
    estimativa_horas NUMERIC(6, 2) NULL,
    concluido_em TIMESTAMP WITH TIME ZONE NULL,
    criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    atualizado_em TIMESTAMP WITH TIME ZONE NOT NULL,
    CONSTRAINT ck_tarefas_status CHECK (
        status IN ('pendente', 'em_andamento', 'bloqueada', 'concluida', 'cancelada')
    ),
    CONSTRAINT ck_tarefas_prioridade CHECK (
        prioridade IN ('baixa', 'normal', 'alta', 'urgente')
    ),
    CONSTRAINT ck_tarefas_prazo_apos_inicio CHECK (
        prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio
    ),
    CONSTRAINT ck_tarefas_estimativa_nao_negativa CHECK (
        estimativa_horas IS NULL OR (estimativa_horas >= 0 AND estimativa_horas <= 9999.99)
    ),
    CONSTRAINT ck_tarefas_descricao_limite CHECK (
        descricao IS NULL OR LENGTH(descricao) <= 5000
    ),
    CONSTRAINT uq_tarefas_projeto_chave_idempotencia UNIQUE (
        projeto_id, chave_idempotencia
    )
);

-- Índices estratégicos para performance e prevenção de table scan
CREATE INDEX ix_tarefas_projeto_id ON tarefas(projeto_id);
CREATE INDEX ix_tarefas_criado_por_usuario_id ON tarefas(criado_por_usuario_id);
CREATE INDEX ix_tarefas_status ON tarefas(status);
CREATE INDEX ix_tarefas_prazo_final ON tarefas(prazo_final);
CREATE INDEX ix_tarefas_projeto_status ON tarefas(projeto_id, status);
CREATE INDEX ix_tarefas_criado_em ON tarefas(criado_em DESC);
```

### 4. Qualidade e Performance
- **Prevenção de N+1:** Listagem com carregamento eagerly planejado do projeto associado via `joinedload(TarefaORM.projeto)` na camada de repositório.
- **Idempotência (conforme 0044):** Header opcional `Idempotency-Key` (1..128) + hash SHA-256 do corpo JSON. Responde `201 Created` na primeira requisição, `200 OK` na repetição idêntica e `409 Conflict` se chave coincidir com payload diferente.
- **Isolamento Multi-tenant Estrito:** Verificação na camada de aplicação e ACL (`LeitorDeProjetosParaTarefas`). Tentativas de acesso a projetos/tarefas de terceiros ou outro Espaço resultam em `404 Not Found` neutro.
- **Fuso Horário:** O cálculo de data de hoje para comparação com `prazo_final` utiliza explicitamente o fuso `America/Sao_Paulo` (`datetime.now(ZoneInfo("America/Sao_Paulo")).date()`).

### 5. Observabilidade & Métricas
- Agregação SQL nativa para os indicadores analíticos (`total`, `pendentes`, `em_andamento`, `bloqueadas`, `concluidas`, `canceladas`, `atrasadas`), minimizando tráfego de dados.
- Logs estruturados para criação, alteração de status, transferência e exclusão de tarefas.

---

## Contratos de API REST (FastAPI)

### Padronização de Erros e Códigos HTTP
- `401 Unauthorized`: Token ausente ou inválido (`TokenInvalidoError`).
- `403 Forbidden`: Usuário sem liberação (`AcessoNaoLiberadoError`).
- `404 Not Found`: Espaço, Projeto ou Tarefa inexistente / de outro usuário (`TarefaNaoEncontradaError`, `ProjetoNaoEncontradoError`).
- `409 Conflict`: Conflito de idempotência (`ChaveIdempotenciaConflitanteError`).
- `422 Unprocessable Entity`: Dados inválidos, violações de schema ou tentativa de criar/transferir para projeto com recurso desabilitado ou status inelegível (`ProjetoSemRecursoTarefasError`, `ProjetoStatusInvalidoParaTarefasError`).

### Endpoints
1. `POST /v1/espacos/{espaco_id}/tarefas`: Criação de tarefa com header `Idempotency-Key`. Retorna `201 Created` ou `200 OK`.
2. `GET /v1/espacos/{espaco_id}/tarefas`: Listagem paginada (`pagina=1..N`, `tamanho_pagina=1..100`), filtros (`projeto_id`, `status`, `prioridade`, `busca`) e ordenação determinística (`criado_em`, `prazo_final`, `prioridade`, `titulo`, com desempate por `id`).
3. `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}/tarefas`: Listagem filtrada por projeto.
4. `GET /v1/espacos/{espaco_id}/tarefas/{tarefa_id}`: Consulta detalhada.
5. `PUT /v1/espacos/{espaco_id}/tarefas/{tarefa_id}`: Edição completa cadastral.
6. `PATCH /v1/espacos/{espaco_id}/tarefas/{tarefa_id}/status`: Alteração de status com ajuste de `concluido_em`.
7. `PATCH /v1/espacos/{espaco_id}/tarefas/{tarefa_id}/transferir`: Transferência para novo projeto elegível do mesmo Espaço.
8. `DELETE /v1/espacos/{espaco_id}/tarefas/{tarefa_id}`: Exclusão com confirmação (`204 No Content`).
9. `GET /v1/espacos/{espaco_id}/tarefas/indicadores`: Contadores agregados do Espaço.
10. `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}/tarefas/indicadores`: Contadores específicos do Projeto.

---

## Design Frontend (Web)

1. **Navegação & Sidebar:**
   - Item `Home → Tarefas` atualizado para `emBreve: false` com `href: /dashboard/espacos/${espacoId}/tarefas`.
   - Botão "Tarefas" na tabela de `Todos os Projetos` navegando para `/dashboard/espacos/${espacoId}/tarefas?projeto_id=${projeto.id}`.
   - Aba "Tarefas" na visão geral do projeto (`/dashboard/espacos/[id]/projetos/[projetoId]`), sem links para configurações individuais de projeto.
2. **Página Principal de Tarefas (`/dashboard/espacos/[id]/tarefas`):**
   - **Indicadores:** Cards com Total, Pendentes, Em andamento, Bloqueadas, Concluídas, Canceladas, Atrasadas e Barra de Progresso com Percentual de conclusão.
   - **Listagem Compacta & Paginação:** Tabela compacta com paginação 1-indexada, seletor de 20/50/100 itens, reset de página ao filtrar e feedback inline.
   - **Empty States:** Se não houver projetos elegíveis, a listagem exibe normalmente tarefas existentes e o botão "Nova Tarefa" orienta o usuário sobre como habilitar projetos.
3. **Modais e Diálogos:**
   - Modal "Nova Tarefa" (com auto-seleção de projeto contextual e suporte a idempotência).
   - Modal "Editar Tarefa".
   - Diálogo "Transferir Tarefa" com confirmação explícita.
   - Diálogo de confirmação de exclusão.
