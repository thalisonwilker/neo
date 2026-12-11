# Plano técnico — Redesign

- **Layouts**: `templates/base.html` passa a `extends` dinâmico (`layout_template`, vindo do context processor `apps.core.context_processors.workspace`): `layouts/global_workspace.html` ou `layouts/project_workspace.html`, ambos filhos de `layouts/base.html` (shell: sidebar + topbar + conteúdo). Páginas existentes continuam estendendo `base.html`.
- **Contexto de workspace**: o context processor identifica o projeto pela rota (`projects:detail/update`, `dashboard:project_*`), valida `owner` e injeta `ws_project`, `ws_modules`, `ws_projects`; no global injeta áreas, inbox e notificações.
- **Registro de módulos**: `apps/projects/modules.py` (`Module`, `UNIVERSAL`, `SPECIALIZED`, `modules_for(project)`).
- **Dependências**: `projects` não importa `calendar_app`/`tasks`; páginas de workspace que agregam apps (tarefas, kanban, calendário, anotações, metas, atividades) vivem em `apps/dashboard/workspace.py` e reutilizam as views existentes com `projeto` fixado.
- **Serviços**: `apps/dashboard/services.py` (indicadores, foco, semana, produtividade, projetos em andamento) com agregações (`Count/Min` filtrados) para evitar N+1.
- **HTMX**: `dashboard:toggle_task` (devolve foco + indicadores + projetos via OOB), `dashboard:week` (parcial do calendário semanal), `dashboard:productivity` (JSON para Chart.js).
- **CSS**: `static/css/neo.css` com tokens `--neo-*` mapeados nas variáveis `--tblr-*`.
- **Atividades**: registrar também anotação criada, compromisso cadastrado e meta atingida.
