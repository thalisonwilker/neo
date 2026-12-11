# Especificação: Épicos, Macros e Tarefas Complexas

**Status**: Aprovada | **Data**: 2026-12-11 | Constituição 1.0.0 (monólito Django, HTMX, Tabler, isolamento por `owner`, testes obrigatórios, pt-BR).

## Hierarquia
Projeto → Épico/Macro (opcional) → Tarefa → Subtarefa (até 2 níveis, já existente) → Checklist. Tarefas continuam podendo existir direto no projeto. "Épico" e "Macro" são **a mesma entidade**; só o rótulo muda por tipo de projeto (Software: Épico; Trabalho: Macroentrega; Empreendedorismo: Iniciativa; Pessoal: Objetivo; Estudos: Etapa de aprendizado; Viagens: Etapa da viagem; Conteúdo: Campanha; Pesquisa: Frente de pesquisa; demais: Épico) e pode ser sobrescrito por projeto.

## Requisitos
- **E1 Épico**: identificador por projeto (`EP-3`), nome, descrição Markdown, objetivo, resultado esperado, critérios de conclusão (itens marcáveis), responsável (texto livre — o Neo é monousuário por dados), prioridade, status, início, prazo, conclusão, cor (roxo padrão), ícone, tags, estimativa, progresso, tarefas, dependências, anotações, histórico. Criar, editar, duplicar, arquivar, consultar; converter tarefa em épico.
- **E2 Status**: Backlog, Planejado, Em andamento, Bloqueado, Em validação, Concluído, Cancelado (por projeto, personalizáveis; cada status pertence a uma *categoria* que guia as regras). Transições validadas por categoria; toda mudança vai ao histórico. Concluir exige todos os critérios marcados (nunca conclui sozinho).
- **E3 Tarefas**: `epic` opcional, `start_date`, `estimate`, `spent`, critérios de aceitação, ordenação manual, status *Cancelada*, comentários. Mover entre épicos do mesmo projeto (subtarefas acompanham). Expandir/recolher subtarefas.
- **E4 Dependências**: tarefa↔tarefa e épico↔épico do mesmo projeto; "Depende de", "Bloqueia" (inverso de depende), "Relacionado a". Sem autorreferência nem ciclos. Bloqueio por dependência (derivado) é distinto de bloqueio manual (status). Concluir com dependências pendentes exige confirmação.
- **E5 Menu contextual**: módulos "Épicos e iniciativas" (rótulo do tipo) e "Roadmap" no registro central; habilitável por projeto; desabilitar preserva dados.
- **E6 Telas**: lista hierárquica expansível, Kanban (drag & drop com regras), Roadmap (semana/mês/trimestre, marcos, dependências, atrasos), filtros (status, prioridade, prazo, responsável, tags). Detalhe com cabeçalho, 7 indicadores e abas Visão geral, Tarefas, Dependências, Cronograma, Documentação, Anotações, Atividades; operações de tarefa via HTMX.
- **E7 Progresso**: por quantidade ou por esforço (horas/pontos), configurável no projeto; ignora canceladas, subtarefas e checklists; sem base ⇒ "sem dados" (nunca 0% enganoso). Progresso do projeto considera todas as tarefas válidas, com ou sem épico.
- **E8 Marcos**: nome, descrição, data, status, critérios; ligados ao projeto ou a um épico; tarefas podem apontar para um marco; aparecem no roadmap e calendário.
- **E9 Integrações**: Home (widget opcional e dispensável), dashboard do projeto (épicos em andamento), calendário (épicos e marcos diferenciados).
- **E10 Segurança**: tudo filtrado por `owner` e projeto; vínculos entre projetos diferentes são rejeitados no backend; arquivar em vez de excluir.

## Fora de escopo (registrado)
Anexos e Documentos (não existem no Neo; a aba Documentação exibe a descrição/objetivo/critérios), relatórios de esforço além dos indicadores do épico/projeto, responsável como usuário (sem compartilhamento).
