# Auditoria de interfaces (Fase 1) e status da refatoração

Layouts: **G** = global, **P** = projeto (escolhido automaticamente), **A** = administração, **Au** = autenticação.
Status: ✅ conforme (layout, cabeçalho, tokens) · 🟡 conforme com pendência registrada.

## Inconsistências encontradas (antes)
- CSS único `static/css/neo.css` misturando tokens, shell, componentes e módulos; cores literais (≈30) em CSS/JS/templates; gráficos com hex fixos.
- Dois cabeçalhos de página diferentes (`page-header/page-title` do Tabler vs `neo-page-head`), com `style="padding:0"`.
- Login/cadastro com markup próprio (layout "page-center"); sem páginas 403/404/500 dedicadas.
- Toast com `style` inline; modal financeiro com `<script>` e CSS próprios; abas duplicadas (finance/épicos).
- ≈90 atributos `style=` estáticos (larguras, alturas, mínimos).
- Componentes em pasta plana `templates/components/`.

## Matriz

| Página | Rota | Módulo | Layout | Problemas | Componentes | Status |
|---|---|---|---|---|---|---|
| Home / Visão geral | `/` | dashboard | G | — (referência) | metric, project_row, task_row, widgets | ✅ |
| Dashboard do projeto | `/projetos/<id>/` | dashboard | P | cabeçalho | kpis, widgets | ✅ |
| Projetos (lista/form/exclusão) | `/projetos/…` | projects | G/P | cabeçalho `page-header` | page_header, form_card, confirm_delete | ✅ |
| Tipos de projeto | `/projetos/tipos/…` | projects | G | idem; `#fff` literal | page_header, form_card | ✅ |
| Atividades | `/projetos/<id>/atividades/` | projects | P | `neo-page-head` | page_header, empty_state | ✅ |
| Tarefas (lista/detalhe/form) | `/tarefas/…` | tasks | G/P | cabeçalho | page_header, filtros, task_row | ✅ |
| Kanban | `/tarefas/kanban/` | tasks | G/P | cabeçalho | colunas/cards | ✅ |
| Checklists/dependências | parciais HTMX | tasks | — | — | _checklist, _deps | ✅ |
| Épicos (lista/detalhe/form/status/marcos/roadmap) | `/projetos/<id>/epicos/…` | epics | P | `neo-page-head` inline; abas próprias | page_header, tabs, breadcrumbs | ✅ |
| Calendário / evento | `/calendario/…` | calendar_app | G | cabeçalho | page_header, FullCalendar | ✅ |
| Anotações | `/notas/…` | notes | G/P | cabeçalho | page_header, form_card | ✅ |
| Metas | `/metas/…` | goals | G | cabeçalho | page_header, progress | ✅ |
| Métricas / relatórios | `/metricas/` | analytics | G | cabeçalho; hex nos gráficos | page_header, period_filter, charts | ✅ |
| Busca | `/busca/` | core | G | cabeçalho | page_header | ✅ |
| Financeiro (todas as abas) | `/projetos/<id>/financeiro/…` | finance | P | cabeçalho, abas, modal, hex nos gráficos | page_header, tabs, dialog, fields, charts | ✅ |
| Perfil | `/contas/perfil/` | accounts | A | markup próprio | administration, form_card | ✅ |
| Login / Cadastro | `/contas/entrar/`, `/contas/cadastro/` | accounts | Au | layout próprio | authentication, fields_stacked | ✅ |
| Projetos internos e Reuniões | `/workspaces/<id>/projetos/`, `/workspaces/<id>/reunioes/`, `/reunioes/` | workprojects/meetings | P/G | novos | page_header, breadcrumbs, form_card | ✅ |
| Erros 403/404/500 | — | core | Au | inexistentes | state | ✅ |
| UI Gallery | `/design-system/` | core | G | nova | todos | ✅ |
| Usuários, permissões, backup global, auditoria global, documentos | — | — | — | **não existem no Neo** (permissões = isolamento por dono; backup só financeiro por projeto) | — | 🟡 fora de escopo |

## Pendências conhecidas
- Páginas operacionais de módulos ainda usam algumas classes do Tabler diretamente (`card`, `btn`, `badge`): aceitas (fundação técnica), tematizadas por tokens.
- Valores dinâmicos de cor (projetos, épicos, categorias) continuam em `style=` com variáveis vindas do banco (mecanismo controlado, via `hex_rgb`).
- Testes de regressão visual automatizados (Playwright) não foram adicionados: sem a dependência instalada; ver relatório.
