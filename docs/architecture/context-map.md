---
name: context-map
description: Bounded contexts e relações do Neo.
alwaysApply: false
---

# Context Map — Neo

> Visão DDD estratégica: os bounded contexts do Neo e seus relacionamentos.

## Bounded Contexts

| Contexto | Subdomínio | Responsabilidade | Camada |
|---|---|---|---|
| **CLI & Commands** | Generic | Parsing de argumentos, despacho de comandos Typer e renderização de saída (Rich / JSON) | `commands/` |
| **Analysis & Correlation** | Core | Regras de análise contextual entre histórias do Shortcut e sugestões de Git (branches e commits) | `services/` |
| **GitHub Integration** | Supporting | Comunicação HTTP com API do GitHub via `GitProvider`, paginação e conversão de DTOs | `integrations/git/api/github/` |
| **Bitbucket Integration** | Supporting | Comunicação HTTP com API do Bitbucket via `GitProvider`, paginação e conversão de DTOs | `integrations/git/api/bitbucket/` |
| **Shortcut Integration** | Supporting | Comunicação HTTP com API do Shortcut via `TaskProvider`, busca de stories, iterações e workflows | `services/tasks/api/shortcut/` |
| **Agent & SDD Orchestration** | Supporting | Diagnóstico, preparação e invocação do Antigravity CLI (`agy`) e esteiras SDD (`spec-driven` / `spec-kit`) | `services/agent_validator.py`, `integrations/agents/` |
| **Personal Finance** | Supporting | Micro gerenciamento financeiro pessoal local: contas bancárias, categorias, despesas, receitas e resumos | `services/finance.py`, `integrations/finance_db.py` |
| **Configuration & Secrets** | Generic | Leitura de preferências (`config.toml`), perfis de ambiente e persistência segura em Keyring | `config.py` |
| **Painel Web (Acesso)** | Generic | Entrada, cadastro, saída e proteção de rotas do painel web; identidade delegada ao Clerk | `web/` |
| **Identidade** | Supporting | Usuário do Neo, Lista de permissão, Primeiro acesso e Espaços; servido pela API FastAPI (ADR-0011) | `domain/identidade/`, `application/identidade/`, `interfaces/api/` |
| **Projetos** | Core | Agregado Projeto, ciclo de vida, configuração modular 1:1 e isolamento por Espaço Trabalho (ADR-0012) | `domain/projetos/`, `application/projetos/`, `infrastructure/db/`, `interfaces/api/` |
| **Tarefas** | Core | Agregado Tarefa, gestão centralizada no Espaço Trabalho vinculada a Projeto elegível, visualização híbrida Lista/Kanban (ADR-0013) | `domain/tarefas/`, `application/tarefas/`, `infrastructure/db/`, `interfaces/api/` |
| **Agenda** | Supporting | Modelo de leitura dos Itens de agenda de todos os Espaços do Usuário; não escreve (ADR-0016, planejado na 0051) | `domain/agenda/`, `application/agenda/`, `infrastructure/db/`, `interfaces/api/` |

## Relações entre contextos

```text
[CLI & Commands]
      │
      ├──(Dependency)──► [Analysis & Correlation]
      │                         │
      │                         ├──(ACL)──► [Git Providers (GitHub & Bitbucket)]
      │                         └──(ACL)──► [Shortcut Integration]
      │
      ├──(Dependency)──► [Agent & SDD Orchestration]
      │                         │
      │                         ├──(Port/Adapter)──► [Antigravity CLI (agy)]
      │                         └──(Port/Adapter)──► [SDD Providers (spec-driven / spec-kit)]
      │
      └──(Dependency)──► [Configuration & Secrets]
```

| Upstream | Downstream | Padrão | Por quê |
|---|---|---|---|
| GitHub API | GitHub Integration | Anti-Corruption Layer (ACL) | Converte respostas da API do GitHub no contrato comum `GitProvider` |
| Bitbucket API | Bitbucket Integration | Anti-Corruption Layer (ACL) | Converte respostas da API do Bitbucket no contrato comum `GitProvider` |
| Shortcut API | Shortcut Integration | Anti-Corruption Layer (ACL) | Isola mudanças de schema do Shortcut do restante do sistema |
| Analysis & Correlation | CLI Commands | Open Host Service | Fornece métodos claros de investigação e análise consumidos pelos comandos |
| Configuration & Secrets | Integrations | Dependency | Injeta credenciais seguras e URLs de base nos clientes HTTP e agentes |
| Clerk (SaaS) | Painel Web (Acesso) | Conformist | O painel adota o modelo de identidade do Clerk; o uso fica restrito a poucos arquivos (ADR-0010) |
| Clerk (SaaS) | Identidade | Anti-Corruption Layer (ACL) | A porta `VerificadorDeToken` traduz token e dados do Clerk; o domínio não conhece o Clerk (ADR-0011) |
| Identidade | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/me`, `/v1/primeiro-acesso`) consumida pelo painel |
| Identidade | Projetos | Anti-Corruption Layer (ACL) | `LeitorDeEspacoParaProjetos` verifica propriedade e tipo do Espaço sem acoplar agregados |
| Projetos | Tarefas | Anti-Corruption Layer (ACL) | `LeitorDeProjetosParaTarefas` valida existência, elegibilidade e pertencimento ao Espaço (ADR-0013) |
| Identidade | Tarefas | Anti-Corruption Layer (ACL) | Identificação do usuário criador e isolamento multi-tenant via Espaço proprietário do Projeto |
| Projetos | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/espacos/{espaco_id}/projetos*`) com transação atômica e `Idempotency-Key` |
| Tarefas | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/espacos/{espaco_id}/tarefas*`) com transação atômica, `Idempotency-Key` e views Lista/Kanban |
| Épicos | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/espacos/{espaco_id}/epicos*`) com progresso agregado de tarefas vinculadas |
| Reuniões | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/espacos/{espaco_id}/reunioes*`) com separação Próximas/Histórico e links externos protegidos |
| Prazos | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/espacos/{espaco_id}/prazos`) com consolidação temporal multi-projeto |
| Tarefas | Agenda | Leitura direta | A Agenda lê Agendamentos e Prazos no esquema, filtrando pelo dono (ADR-0016) |
| Reuniões | Agenda | Leitura direta | A Agenda lê Reuniões que se sobrepõem ao período (ADR-0016) |
| Identidade | Agenda | Leitura direta | Dono, nome e tipo dos Espaços (ADR-0016) |
| Agenda | Painel Web (Acesso) | Open Host Service | API v1 (`/v1/agenda*`), planejada na 0051 |

## Diagramas
Diagramas visuais detalhados em Mermaid disponíveis em [`diagrams.md`](./diagrams.md).
