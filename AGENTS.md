# Instruções permanentes para agentes de IA — Neo

Este arquivo é a **única fonte de instruções para agentes**. Outras ferramentas (Claude Code, Copilot, Cursor…) devem apenas referenciá-lo; não duplique regras.

## Antes de implementar
1. Leia a constituição: `.specify/memory/constitution.md` (especialmente o princípio 9, consistência visual).
2. Mudanças funcionais seguem o Spec Kit: `specs/<feature>/{spec,plan,tasks}.md`.
3. Para interface, leia `docs/design-system/README.md` e consulte a UI Gallery (`/design-system/`, staff ou DEBUG).

## Glossário (leia antes de nomear coisas)
Na interface: **Workspace** (contêiner de um tipo: Trabalho, Pessoal…), **Projeto** (entrega dentro de um workspace) e **Reunião**.
No código o workspace continua sendo `apps.projects.Project` (FKs `project`, `ws_project`, `project_pk`); o Projeto interno é `apps.workprojects.WorkProject` e a reunião `apps.meetings.Meeting`. Detalhes em `specs/005-workspaces/spec.md`. URLs: `/workspaces/<id>/…` (o antigo `/projetos/…` redireciona).

## Regras de interface (obrigatórias)
- Inspecione componentes e páginas existentes (Home global e equivalentes) **antes** de criar algo.
- Estenda `base.html` (ele escolhe layout global/projeto); use `layouts/administration.html` para configurações e `layouts/authentication.html` para login/erros. **Nunca** crie sidebar, topbar ou layout principal próprio.
- Comece por um padrão de `templates/patterns/` e reutilize `templates/components/` (cabeçalho: `headers/page_header.html`).
- Use somente tokens `--neo-*` (`static/neo/css/`). Proibido: cor literal, `style=` estático, CSS duplicado, bibliotecas visuais concorrentes, identidade visual própria por módulo. Estilos novos entram em `static/neo/css/components.css`, usando tokens.
- Toda página implementa estados vazio, erro, carregando e validação; texto em pt-BR.
- Cor nunca é a única pista (use texto/ícone). Semântica: azul=info, verde=receita/sucesso, vermelho=despesa/erro, amarelo=alerta/previsão, roxo=épicos/aportes.
- Componente novo: justifique, documente em `docs/design-system/components.md` e adicione à UI Gallery.
- Valide tema claro **e** escuro e a largura 390px.

## Testes
- `DJANGO_DEBUG=1 .venv/bin/python manage.py test` (SQLite) deve passar, incluindo `apps/core/tests_design_system.py` (conformidade visual).
- Docker: `docker compose up -d --build web` após mudanças (porta 8765).
- Não instale pacotes novos sem aprovação; não altere arquivos originais do Tabler; commit/push só quando o usuário pedir.
