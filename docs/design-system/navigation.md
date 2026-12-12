# Navegação

- **Sidebar global** (`navigation/sidebar_global.html`): Workspace global, Minhas áreas (apenas em uso/criadas), configurações.
- **Sidebar contextual** (`navigation/sidebar_project.html`): módulos habilitados do projeto (registro `apps/projects/modules.py`), seguidos de Configurações e Início (volta ao global) no mesmo menu; sem a marca no topo.
- **Topbar**: busca global, seletor de projetos (só dentro de um workspace), notificações, tema, usuário. Criação fica no botão de cada listagem.
- **Seletor de projetos** (`navigation/project_selector.html`): inclui "Novo projeto". O projeto escolhido vai na URL (`?wp=`) e é lembrado por workspace; páginas não criam filtro de projeto próprio — use `apps/workprojects/context.py` (spec 006).
- **Breadcrumbs** em detalhes/subpáginas; **abas** com `navigation/tabs.html` (`aria-current="page"` na ativa).
- Os menus são montados em `apps/core/context_processors.py`, nunca por links soltos nos templates.

## Menus de workspace e projeto (spec 008)
- **Workspace** (`sidebar_project.html`), lista sem grupos: Visão geral, Projetos, Tarefas, Calendário, Reuniões, Financeiro, Anotações; depois Configurações e Início.
- **Projetos** do workspace: abas Lista, Roadmap e Épicos (`tabs.html`).
- **Projeto** (`sidebar_workproject.html`), usado quando há um projeto em foco: link para o workspace no topo e os grupos Execução, Entrega, Git, Financeiro, IA e Integrações; depois Configurações do projeto e Início.
- Item sem página usa `nav_soon.html` ("em breve").
