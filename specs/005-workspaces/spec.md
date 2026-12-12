# Spec 005 — Workspaces, Projetos internos e Reuniões

## Glossário (UI × código)
| Termo na interface | Código (legado mantido) |
|---|---|
| **Workspace** (antigo "Projeto"): contêiner de um tipo (Trabalho, Pessoal…) | `apps.projects.Project`, FKs `project`, `ws_project`, `project_pk` |
| **Tipo de workspace** (antigo "Tipo de projeto") | `ProjectType` |
| **Projeto** (novo; entrega dentro de um workspace) | `apps.workprojects.WorkProject` |
| **Reunião** (novo) | `apps.meetings.Meeting` |

Motivo de manter os nomes de código: renomear `Project`→`Workspace` em todas as FKs, migrações e ~220 testes tem alto risco sem ganho funcional; a interface e as URLs usam o novo vocabulário.

## Requisitos
1. Toda a interface passa a dizer **Workspace** onde dizia "Projeto" (menus, títulos, formulários, busca, home). URLs: `/workspaces/…` (antigo `/projetos/…` redireciona, preservando o restante do caminho).
2. Cada workspace contém: Dashboard, Calendário, Tarefas, Reuniões, Projetos, Roadmap, Objetivo (metas), Épicos e Financeiro (conforme tipo/flags), em **menu agrupado** (Home, Entrega, Financeiro, IA, Integrações) para todos os tipos.
3. **Projetos** (novo): nome, descrição, status, prioridade, datas, cor opcional; pertence a um workspace; tarefas podem ser vinculadas (opcional); progresso calculado pelas tarefas vinculadas. CRUD em `/workspaces/<id>/projetos/`.
4. **Reuniões** (novo): título, início/fim, local/link, participantes, pauta, ata, decisões, status (agendada/realizada/cancelada), projeto opcional; CRUD em `/workspaces/<id>/reunioes/`; aparecem no calendário (global e do workspace); lista global agregada em `/reunioes/` (menu global).
5. Isolamento por `owner`; vínculos devem pertencer ao mesmo workspace.
6. Dados existentes preservados (migração só adiciona).
7. No detalhe da tarefa, um select permite adicionar a tarefa a um projeto, trocar de projeto (de qualquer workspace do usuário) ou removê-la. O workspace da tarefa passa a ser o do projeto e as subtarefas acompanham; com vínculos de dependência a troca de workspace é recusada. Subtarefa só escolhe projetos do workspace da tarefa pai.
8. Menu global: Dashboard, Calendário, Tarefas, Reuniões, Anotações, Relatórios, Workspaces, Configurações.

## Fora de escopo
Renomear modelos/tabelas; IA e Integrações (continuam "em breve"); compartilhamento de workspaces.
