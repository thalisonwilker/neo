# Guia de contribuição visual (checklist obrigatório)

1. Ler esta documentação e a constituição (`.specify/memory/constitution.md`).
2. Analisar a Home e páginas equivalentes.
3. Escolher o padrão de página (`templates/patterns/`).
4. Reutilizar componentes; só criar novo com justificativa.
5. Usar **somente tokens** (`var(--neo-*)`); sem hex/rgb, sem `style=` desnecessário, sem CSS por módulo fora de `components.css`.
6. Respeitar layouts global/projeto/admin/auth (sem sidebar própria).
7. Implementar estados: vazio, erro, carregando, validação, desabilitado.
8. Validar tema claro e escuro; mobile (390px) e desktop.
9. Validar acessibilidade (teclado, foco, rótulos, contraste).
10. Documentar o componente aqui e adicioná-lo à UI Gallery.
11. Rodar `manage.py test` (inclui `apps/core/tests_design_system.py`, que falha em cores literais).

Proibido: identidade visual própria por módulo, componentes duplicados, layouts principais isolados, cores arbitrárias, bibliotecas visuais concorrentes, páginas sem estado vazio/erro, dados fictícios em páginas operacionais.
