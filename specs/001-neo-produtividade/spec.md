# Especificação: Neo — Gestão de Projetos e Produtividade

**Status**: Aprovada | **Data**: 2026-12-11

## Visão
Aplicação web para centralizar projetos, tarefas, compromissos, anotações e metas pessoais e profissionais, com uma Home que funciona como central de produtividade.

## Histórias de usuário (por prioridade)

### P1 — Contas
- Cadastro, login, logout e edição de perfil. Todo dado pertence a um usuário e é invisível para outros.
- **Aceite**: usuário A não acessa (404) objetos do usuário B; rotas privadas redirecionam ao login.

### P1 — Tipos de projeto
- CRUD + arquivamento com nome, descrição, cor e ícone. 14 tipos padrão criados no cadastro do usuário: Pessoal, Trabalho, Empreendedorismo, Hobby, Estudos, Finanças, Saúde e bem-estar, Pesquisa e inovação, Metas e objetivos, Viagens e eventos, Família, Criação de conteúdo, Ideias, Comunidade.
- **Aceite**: nome único por usuário; arquivado some das seleções, mas preserva projetos existentes.

### P1 — Projetos
- Campos: nome, descrição, tipo, status (planejado, ativo, pausado, concluído, arquivado), prioridade (baixa, média, alta, urgente), início, prazo, flag "evolução contínua" (sem prazo), tags, progresso (% de tarefas concluídas), histórico de atividades.
- Detalhe do projeto lista tarefas, notas e eventos relacionados.
- **Aceite**: prazo não pode ser anterior ao início; projeto contínuo ignora prazo; progresso = concluídas/total.

### P1 — Tarefas
- Vinculadas a projeto (opcional → Caixa de entrada se sem projeto), subtarefas, checklist, prioridade, prazo, status (pendente, em andamento, bloqueada, concluída), recorrência (diária, semanal, mensal, anual com intervalo), visualizações lista/Kanban/calendário, filtros (projeto, tipo, prioridade, prazo, status).
- Concluir tarefa recorrente gera a próxima ocorrência.
- **Aceite**: Kanban move status via HTMX; filtros combináveis.

### P1 — Home/Dashboard
- Cards: projetos ativos/concluídos, tarefas de hoje, atrasadas, próximos compromissos, calendário mensal/semanal, progresso de projetos, distribuição por categoria (Chart.js), indicadores, notas rápidas, atividades recentes, metas em andamento, atalhos de criação. Filtro por período e tipo de projeto.

### P2 — Calendário
- FullCalendar (mês, semana, dia, agenda) reunindo tarefas com prazo, prazos de projetos e eventos próprios (CRUD).

### P2 — Anotações
- Markdown (renderizado e sanitizado), tags, favoritos, busca; vínculo opcional a projeto/tarefa.

### P2 — Metas
- Objetivo, prazo, indicador (valor atual/alvo ou % automático por projetos/tarefas vinculados), vínculo a projetos e tarefas.

### P2 — Métricas
- Concluídas por período, taxa de conclusão, atrasadas, evolução de projetos, distribuição por área, cumprimento de prazos, produtividade semanal/mensal.

### Transversal
- Menu lateral recolhível, busca global (projetos, tarefas, notas), tema claro/escuro persistido, pt-BR, responsivo.

## Requisitos não funcionais
Docker Compose (web + PostgreSQL), variáveis de ambiente, CSRF, testes automatizados, migrations versionadas.
