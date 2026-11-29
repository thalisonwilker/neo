---
name: design
description: Technical Design Doc — feature 0046 (Configurações do módulo Projetos).
alwaysApply: false
---

# Technical Design Doc — 0046-configuracoes-modulo-projetos

> **Tier:** arquitetural · **Status:** em review · **Data:** 2026-11-29
> **Dono:** Thalyson Wilker

## Contexto da Funcionalidade
O bounded context `Projetos` introduzido na feature 0044 e expandido na 0045 já suporta criação e listagem paginada. A feature 0046 fecha o tripé da seção **Projetos** da sidebar contextual de Trabalho, implementando a gestão de preferências globais e governança do módulo por Espaço Trabalho.

---

## Cobertura dos 5 Eixos

### 1. Tech Stack
- **Backend:** Python >= 3.13 com FastAPI, Pydantic v2 e SQLAlchemy 2.0 (async).
- **Banco de dados:** PostgreSQL (produção/dev) e SQLite in-memory (testes unitários/integração).
- **Migrations:** Alembic (`0004_configuracoes_modulo_projetos`).
- **Frontend:** Next.js 16 (App Router), React 19, Tailwind CSS v4, Base UI / Shadcn tabs e form components.
- **Testes:** Pytest + coverage (backend) e Vitest + Testing Library + v8 coverage (frontend).

### 2. Arquitetura em Camadas (DDD)
A dependência aponta estritamente para dentro:
- **`domain/projetos/`:** Entidade `ConfiguracaoDeProjetosDoEspaco`, enums, value objects e porta `RepositorioDeConfiguracaoProjetosEspaco`.
- **`application/projetos/`:** Casos de uso:
  - `ObterConfiguracaoProjetosEspaco`: recupera configuração (criando com defaults se não existir) e injeta o cálculo dinâmico de `BalancoCargaHorariaEspaco`.
  - `AtualizarConfiguracaoProjetosEspaco`: validação e atualização atômica das preferências.
- **`infrastructure/db/`:** Tabela `espaco_projetos_configuracoes` e implementação SQLAlchemy do repositório.
- **`interfaces/api/`:** Endpoints REST em `routes.py`:
  - `GET /v1/espacos/{espaco_id}/projetos/configuracoes`
  - `PUT /v1/espacos/{espaco_id}/projetos/configuracoes`

### 3. Infraestrutura & Persistência

Nova tabela no banco relacional:

```sql
CREATE TABLE espaco_projetos_configuracoes (
    espaco_id UUID PRIMARY KEY REFERENCES espacos(id) ON DELETE CASCADE,
    padrao_tipo VARCHAR(40) NOT NULL DEFAULT 'desenvolvimento_software',
    padrao_ciclo_vida VARCHAR(30) NOT NULL DEFAULT 'evolucao_continua',
    padrao_metodologia VARCHAR(30) NOT NULL DEFAULT 'kanban',
    padrao_prioridade VARCHAR(20) NOT NULL DEFAULT 'normal',
    
    -- 9 recursos modulares padrao
    recurso_tarefas BOOLEAN NOT NULL DEFAULT true,
    recurso_epicos BOOLEAN NOT NULL DEFAULT true,
    recurso_roadmap BOOLEAN NOT NULL DEFAULT true,
    recurso_controle_horas BOOLEAN NOT NULL DEFAULT true,
    recurso_documentacao BOOLEAN NOT NULL DEFAULT true,
    recurso_controle_financeiro BOOLEAN NOT NULL DEFAULT false,
    recurso_git_deploys BOOLEAN NOT NULL DEFAULT false,
    recurso_agentes_skills BOOLEAN NOT NULL DEFAULT false,
    recurso_workflows_automacoes BOOLEAN NOT NULL DEFAULT false,
    
    -- Planejamento de Carga Horaria
    politica_carga_horaria VARCHAR(20) NOT NULL DEFAULT 'alerta',
    
    -- Alertas de Prazo
    alertas_ativo BOOLEAN NOT NULL DEFAULT true,
    alertas_dias_antecedencia INTEGER NOT NULL DEFAULT 7,
    alertas_prazo_proximo BOOLEAN NOT NULL DEFAULT true,
    alertas_prazo_vencido BOOLEAN NOT NULL DEFAULT true,
    
    -- Visibilidade Padrao
    visibilidade_status VARCHAR(255) NOT NULL DEFAULT 'planejamento,em_andamento,pausado',
    
    -- Politica de Arquivamento
    arquivamento_ativo BOOLEAN NOT NULL DEFAULT false,
    arquivamento_dias_conclusao INTEGER NULL DEFAULT 30,
    arquivamento_dias_cancelamento INTEGER NULL DEFAULT 30,
    arquivamento_dias_inatividade INTEGER NULL DEFAULT 90,
    
    criado_em TIMESTAMPTZ NOT NULL,
    atualizado_em TIMESTAMPTZ NOT NULL,

    CONSTRAINT ck_espaco_proj_cfg_politica 
        CHECK (politica_carga_horaria IN ('livre', 'alerta', 'restritiva')),
    CONSTRAINT ck_espaco_proj_cfg_dias_alerta 
        CHECK (alertas_dias_antecedencia >= 1 AND alertas_dias_antecedencia <= 365)
);
```

### 4. Qualidade & Testes
- **Backend:** Testes unitários de regras de domínio, testes de repositório (com rollback transacional) e testes de API E2E (respeitando 401, 403, 404 neutro, 422).
- **Frontend:** Testes de componentes por aba no Vitest com verificação de acessibilidade por teclado e leitores de tela. Cobertura mantida > 90%.

### 5. Observabilidade & Auditoria
- Logs estruturados nas alterações de configuração contendo `usuario_id`, `espaco_id` e diff dos campos alterados (sem vazar dados sensíveis).
- Métrica de recusa por sobrecarga restritiva registrada nos logs da API.
