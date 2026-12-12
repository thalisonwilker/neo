# Spec 008 — Menus de Workspace e de Projeto

**Status**: aprovada pelo usuário em conversa (estrutura dos menus). Substitui o menu agrupado da spec 005 (req. 2) e a sidebar do projeto da spec 007 (FR-019).

Vocabulário: ver `specs/005-workspaces/spec.md`.

## Problema
O menu do workspace repetia quase todos os módulos do projeto, e os dois se confundiam. O workspace passa a servir para **decidir onde agir**; o projeto, para **executar**.

## Requisitos
- **FR-01** Menu do workspace, sem grupos: Visão geral, Projetos, Tarefas, Calendário, Reuniões, Financeiro, Anotações; depois Configurações e Início. Financeiro só com o módulo ligado.
- **FR-02** A seção Projetos tem as visões Lista, Roadmap e Épicos (as duas últimas só com épicos ligados), no nível do workspace.
- **FR-03** Metas deixa o menu e ganha um bloco na Visão geral do workspace, com link para a página.
- **FR-04** Menu do projeto: link para o workspace no topo e os grupos
  Execução (Visão geral, Calendário, Tarefas, Reuniões, Anotações), Entrega (Objetivos, Épicos, Roadmap),
  Git (Visão geral, Commits, Branches, PRs), Financeiro (Resumo, Receitas, Despesas),
  IA (Agentes, Skills, Workflows, Automações), Integrações (Gerenciador de tarefas, Agenda);
  depois Configurações do projeto e Início.
- **FR-05** Itens sem página aparecem desabilitados com "em breve": todo o Git, IA e Integrações.
- **FR-06** Kanban sai do menu; continua como alternância Lista/Kanban em Tarefas.

## Fora de escopo
Páginas e integrações de Git, IA, gerenciador de tarefas e Agenda; vínculo de épicos, roadmap, financeiro e anotações com projeto (spec 007, fases 5 e 6). Enquanto não houver vínculo, o aviso de "dados do workspace inteiro" continua.
