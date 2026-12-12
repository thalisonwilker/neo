# Spec 006 — Contexto de projeto no cabeçalho do workspace

Vocabulário: ver `specs/005-workspaces/spec.md` (Workspace = `projects.Project`; Projeto = `workprojects.WorkProject`).

## Histórias
1. (P1) Dentro de um workspace, escolho um projeto no cabeçalho e as páginas compatíveis passam a mostrar só os dados dele.
2. (P1) Volto para "Todos os projetos" e vejo o consolidado do workspace, inclusive registros sem projeto.
3. (P2) Crio um projeto sem sair da página; ele já fica selecionado.
4. (P2) Ao criar tarefa ou reunião com um projeto selecionado, o vínculo vem preenchido.

## Requisitos
- **FR-01** O cabeçalho é uma barra única. O menu "Criar novo" foi removido (cada listagem tem o próprio botão de criação); dentro de um workspace, o seletor de projetos ocupa o lugar dele e traz a opção "Novo projeto". O nome do workspace não se repete no cabeçalho (já está na sidebar).
- **FR-02** Seletor único e compartilhado: "Todos os projetos" + projetos abertos (não arquivados; planejado, em andamento ou pausado) do workspace, com nome, ícone, status (texto e cor) e busca. O projeto selecionado aparece mesmo se encerrado.
- **FR-03** O contexto vai na URL (`?wp=<id>` ou `?wp=todos`), que tem prioridade; a última escolha é lembrada por workspace na sessão. Projeto excluído, arquivado, alheio ou de outro workspace → "Todos os projetos".
- **FR-04** "Novo projeto" abre um modal (nome, descrição, status, prioridade) com link para o formulário completo; ao salvar, a página atual recarrega com o projeto selecionado e uma mensagem de sucesso.
- **FR-05** Filtragem só onde há vínculo real (tabela abaixo). Onde não há, um aviso informa que os dados são do workspace inteiro.
- **FR-06** Novas tarefas (formulário e criação rápida em épico) e reuniões recebem o projeto selecionado; o usuário pode trocar ou limpar no formulário.
- **FR-07** O filtro de projeto das páginas do workspace (Tarefas/Kanban) é removido; o subtítulo identifica o projeto ou a visão consolidada.
- **FR-08** Todo identificador recebido é validado no backend por dono e workspace.

- **FR-09** (spec 007) Com um projeto selecionado, ou numa página do próprio projeto, a sidebar passa a ser a do projeto; "Todos os projetos" volta à sidebar do workspace. Projetos com status Ideia e Bloqueado também são "abertos". O projeto passou a ter tipo, ícone e cor próprios.

## Compatibilidade dos módulos
| Módulo | Vínculo com Projeto | Comportamento com projeto selecionado |
|---|---|---|
| Tarefas, Kanban | `Task.work_project` | filtrado |
| Reuniões | `Meeting.work_project` | filtrado |
| Dashboard do workspace | parcial | indicadores de tarefas e produtividade filtrados; projetos e financeiro do workspace |
| Calendário | parcial | tarefas e reuniões filtradas; demais itens do workspace |
| Épicos, Marcos, Roadmap, Anotações, Calendário, Financeiro | `work_project` (spec 007) | só o projeto; registros sem projeto aparecem em "Todos os projetos" |
| Categorias, contas e configurações financeiras | não há | workspace inteiro, com aviso |
| Metas, Atividades | não há | workspace inteiro, com aviso |
| Documentação | módulo ainda não implementado | — |
| Métricas | página apenas global (fora de workspace) | sem barra contextual |

No Roadmap (spec 007, FR-023), "Todos os projetos" mostra os próprios projetos do workspace, e um projeto selecionado mostra os épicos e marcos dele.

## Fora de escopo
Novos campos ou FKs (projeto não tem ícone nem cor próprios: usa ícone padrão com a cor do status); contexto nas páginas globais.

## Critérios de sucesso
Os dos requisitos acima, verificados por testes em `apps/workprojects/tests_context.py`, sem regressões, nos temas claro e escuro e a 390px sem rolagem horizontal.
