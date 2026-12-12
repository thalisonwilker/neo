# Especificação: Redesign do Dashboard Global e Navegação Contextual

**Status**: Aprovada | **Data**: 2026-12-11 | **Referência visual**: imagem do dashboard Neo (tema escuro) fornecida pelo usuário.

## Escopo
Refatorar a interface existente (Tabler UI + HTMX + Chart.js + FullCalendar) sem alterar modelos de dados nem regras de negócio.

## Requisitos
- **R1 Design system**: tokens em CSS Custom Properties (`static/css/neo.css`) — fundo `#0F172A`, sidebar `#111827`, card `#162131`, borda `#293548`, primária `#3B82F6`, textos `#F1F5F9`/`#94A3B8`, sucesso `#10B981`, atenção `#F59E0B`, urgência `#EF4444`, roxo `#A78BFA`, ciano `#22D3EE`. Inter, raios 8–12 px, temas escuro (padrão) e claro. Arquivos do Tabler não são alterados.
- **R2 Estrutura**: sidebar (250 px, recolhível, drawer no mobile), topbar (64 px) e conteúdo em largura total (padding 24–32 px, gap 16–24 px).
- **R3 Sidebar global**: Workspace Global (Visão geral, Caixa de entrada com contador, Todos os projetos, Minhas tarefas, Calendário, Anotações, Metas, Relatórios); Minhas áreas (tipos de projeto não arquivados, ícone, cor, nº de projetos ativos, "Nova área"; clique filtra `projects:list?tipo=`); Configurações e Tipos de projetos.
- **R4 Topbar**: busca global, seletor de projetos dentro de um workspace (spec 006; o menu "Criar novo" foi removido), notificações (tarefas atrasadas reais), tema, avatar/menu.
- **R5 Dashboard global**: saudação + data pt-BR; 4 indicadores clicáveis (projetos ativos, tarefas hoje, atrasadas, concluídas na semana) com comparação só quando há base; Meu foco hoje (conclusão via HTMX, atualiza indicadores); Minha semana (HTMX, navegação entre semanas, dia selecionado, compromissos); Projetos em andamento (linha clicável, progresso real); Produtividade semanal (Chart.js, seletor 7/14/30 dias); Anotações recentes (fixada = favorita); Atividades recentes (registros reais).
- **R6 Workspace do projeto**: ao abrir um projeto a sidebar global é **substituída** pela contextual (cabeçalho com ícone, nome, tipo, status, seletor de projeto; módulos; rodapé com Configurações do projeto e Voltar ao Workspace Global). Menus gerados por registro central (`apps/projects/modules.py`); módulos não implementados não aparecem; especializados por tipo ficam registrados porém desligados até existirem.
- **R7 Dashboard do projeto**: nome, descrição, status, progresso, indicadores, tarefas prioritárias, próximas entregas, semana, anotações, atividades.
- **R8 Dados**: tudo via ORM, filtrado por `owner`; sem N+1 nas listas; estados vazios úteis; sem valores inventados.
- **R9 Responsivo**: desktop 4 indicadores; tablet 2; mobile em coluna com sidebar drawer; sem rolagem horizontal.

## Critérios de aceite
Os da solicitação (itens 1–13), verificados por testes automatizados (isolamento, HTMX, registro de módulos, contexto da sidebar) e comparação visual por screenshots.

## Fora de escopo (registrado)
Módulos especializados por tipo (Hábitos, Roteiros…), Documentos e personalização por projeto de módulos habilitados: o registro os prevê, mas permanecem ocultos até haver implementação.
