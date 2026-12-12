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
| Estado vazio / erro / negado | `feedback/empty_state·error_state·permission_denied.html` | icon/title/text/url; action (rótulo do link); button=True vira botão primário |
| Carregando / skeleton | `feedback/loading·skeleton.html` | text / lines |
| Excluir | `feedback/confirm_delete.html` | object, back |
| Modal / drawer | `overlays/dialog.html` | id, mode (modal\|drawer), label |
| Gráficos | `charts/*.js.html` | (lê tokens via `getComputedStyle`) |
| Widgets | `widgets/*.html` | atividade, notas, semana, épicos, financeiro |

Cada componente: suporta os dois temas (somente tokens), é responsivo e acessível (rótulos, `aria-*`, foco visível). Novos componentes exigem justificativa neste arquivo **e** entrada na UI Gallery.

## Formulário em linha (`.neo-inline-form`)
Formulário curto no rodapé de um cartão (checklist, comentários, vínculos): campos flexíveis e um botão, com quebra de linha em telas estreitas. Usado no detalhe da tarefa.

## Seletor de projetos (`.neo-project-select`)
- `components/navigation/project_selector.html`: dropdown Tabler na topbar, com busca (`data-neo-filter`), "Todos os projetos", projetos em aberto com status em texto e cor e "Novo projeto". Componente único; não criar seletores por página.
- `components/navigation/scope_label.html`: subtítulo "Projeto: X" / "Todos os projetos do workspace".
- `.neo-scope-note`: aviso de que o módulo mostra dados do workspace inteiro.

## Linha do tempo / Roadmap (`components/charts/roadmap_gantt.html`, `.neo-gantt*`)
**Por que existe**: nenhum componente posicionava itens no tempo com progresso. Dados de `apps.core.timeline.build(items, zoom)`; parâmetros `road`, `label` (nome acessível da região) e `column`.

- Coluna de nomes fixa; a rolagem horizontal fica dentro do card (`role="region"`, focável pelo teclado) e abre no dia atual.
- Barra = início→prazo, preenchida pelo progresso; tracejada e aberta = evolução contínua; losango = data única ou marco; sem data = texto.
- Cores por significado: projeto `--neo-general`, épico `--neo-epic`, marco `--neo-planned`, concluído `--neo-success`, atrasado `--neo-danger`; hoje `--neo-primary`. O estado também aparece em texto.
- Vazio: o chamador usa `components/feedback/empty_state.html`.

## Passos de formulário (`components/navigation/steps.html`, `.neo-steps`)
**Por que existe**: `navigation/tabs.html` troca de página; aqui os passos alternam seções de um único formulário, sem perder o que foi digitado.

- Parâmetro `items` [(âncora, rótulo)]; cada seção do formulário leva `data-neo-step="<âncora>"` e a página carrega `project-steps.js`.
- Com `data-neo-steps-guided` (cadastro) aparecem "Voltar" e "Próximo"; sem ele (configurações) a navegação é livre. "Salvar" fica sempre disponível.
- Passo com erro recebe ícone com texto e é aberto. Sem JavaScript, todas as seções ficam visíveis.
- Listas repetíveis: `workprojects/_items.html` (formset) com `.neo-item`.
