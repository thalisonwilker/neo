# Layouts

Todos estendem `layouts/base.html` (head, tokens, scripts, toasts, link "pular para o conteúdo"). Páginas estendem **`base.html`**, que escolhe o layout pelo context processor `workspace`.

| Layout | Arquivo | Uso |
|---|---|---|
| Global | `layouts/global_workspace.html` | Páginas gerais (sidebar global, topbar, criação rápida, notificações) |
| Projeto | `layouts/project_workspace.html` | Páginas internas do projeto (sidebar contextual, retorno ao global, seletor) |
| Administração | `layouts/administration.html` | Perfil, tipos de projeto, backup, auditoria (navegação secundária) |
| Autenticação | `layouts/authentication.html` | Login, cadastro, páginas de erro |

`layouts/app_shell.html` é a estrutura comum (sidebar + topbar + `<main id="main-content">`). **Não crie sidebars/topbars próprias.**
