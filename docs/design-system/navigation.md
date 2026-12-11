# Navegação

- **Sidebar global** (`navigation/sidebar_global.html`): Workspace global, Minhas áreas (apenas em uso/criadas), configurações.
- **Sidebar contextual** (`navigation/sidebar_project.html`): módulos habilitados do projeto (registro `apps/projects/modules.py`) + retorno ao Workspace Global.
- **Topbar**: busca global, "Criar novo", notificações, tema, usuário.
- **Breadcrumbs** em detalhes/subpáginas; **abas** com `navigation/tabs.html` (`aria-current="page"` na ativa).
- Novos módulos de projeto entram pelo registro de módulos, nunca por links soltos.
