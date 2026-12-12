# Plano — Spec 008

Sem modelos, migrações ou rotas novas.

- `apps/core/context_processors.py`: monta `ws_menu` (lista) e `project_menu` (grupos); item sem URL = "em breve".
- `components/navigation/sidebar_project.html` e `sidebar_workproject.html`: renderizam os dois menus.
- `components/navigation/project_views.html`: abas Lista/Roadmap/Épicos (reusa `tabs.html`), incluídas em `workprojects/list.html` e `epics/list.html`.
- `apps/projects/views.py` + `projects/dashboard.html`: bloco Metas.
- Testes de navegação e `docs/design-system/navigation.md`.
