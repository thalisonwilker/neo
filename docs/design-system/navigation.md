# Navegação

- **Sidebar global** (`navigation/sidebar_global.html`): Workspace global, Minhas áreas (apenas em uso/criadas), configurações.
- **Sidebar contextual** (`navigation/sidebar_project.html`): módulos habilitados do projeto (registro `apps/projects/modules.py`), seguidos de Configurações e Início (volta ao global) no mesmo menu; sem a marca no topo.
- **Topbar**: busca global, seletor de projetos (só dentro de um workspace), notificações, tema, usuário. Criação fica no botão de cada listagem.
- **Seletor de projetos** (`navigation/project_selector.html`): inclui "Novo projeto". O projeto escolhido vai na URL (`?wp=`) e é lembrado por workspace; páginas não criam filtro de projeto próprio — use `apps/workprojects/context.py` (spec 006).
- **Breadcrumbs** em detalhes/subpáginas; **abas** com `navigation/tabs.html` (`aria-current="page"` na ativa).
- Novos módulos de projeto entram pelo registro de módulos, nunca por links soltos.

## Sidebar do projeto (spec 007)
`components/navigation/sidebar_workproject.html`, usada dentro do layout contextual quando há um projeto em foco. Reusa `neo-project-head` e `neo-nav-*`; o único CSS novo é `neo-nav-wrap` (rótulos longos quebram linha). Grupos: Planejamento, Execução, Gestão e Configurações (inclui "Voltar ao workspace" e "Voltar ao Workspace Global"). Só lista módulos que já têm página; o menu é montado em `apps/core/context_processors.py`.
