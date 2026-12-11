# Biblioteca de componentes

Verifique **antes** de criar: se existir equivalente, reutilize. Todos em `templates/components/<grupo>/`; use `{% include "…" with param=valor %}`.

| Componente | Arquivo | Parâmetros |
|---|---|---|
| Cabeçalho de página | `headers/page_header.html` | title, description, icon, primary_url/label/icon, secondary_url/label, actions |
| Cabeçalho de seção | `headers/section_header.html` | title, icon, url, label |
| Breadcrumbs | `navigation/breadcrumbs.html` | crumbs |
| Abas | `navigation/tabs.html` | items [(key,label,url)], current, label |
| Paginação | `navigation/pagination.html` | page_obj |
| Sidebars / Topbar | `navigation/sidebar_global·sidebar_project·topbar.html` | (contexto `workspace`) |
| Metric card / KPIs | `cards/metric_card.html`, `cards/kpis.html` | label, value, icon, tone, href |
| Linhas | `cards/project_row·task_row.html` | project / task |
| Progresso | `cards/progress.html`, `cards/epic_progress.html` | value, color |
| Campos de formulário | `forms/fields.html` (grade), `forms/fields_stacked.html` (coluna) | form |
| Card de formulário | `forms/form_card.html` | form, title, cancel |
| Busca / período | `forms/search_input.html`, `forms/period_filter.html` | name, placeholder, value |
| Alerta | `feedback/alert.html` | kind, text, dismissible, icon |
| Toast | `feedback/toasts.html` + `neoToast(msg)` | — |
| Estado vazio / erro / negado | `feedback/empty_state·error_state·permission_denied.html` | icon/title/text/url |
| Carregando / skeleton | `feedback/loading·skeleton.html` | text / lines |
| Excluir | `feedback/confirm_delete.html` | object, back |
| Modal / drawer | `overlays/dialog.html` | id, mode (modal\|drawer), label |
| Gráficos | `charts/*.js.html` | (lê tokens via `getComputedStyle`) |
| Widgets | `widgets/*.html` | atividade, notas, semana, épicos, financeiro |

Cada componente: suporta os dois temas (somente tokens), é responsivo e acessível (rótulos, `aria-*`, foco visível). Novos componentes exigem justificativa neste arquivo **e** entrada na UI Gallery.
