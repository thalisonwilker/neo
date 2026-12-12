# Feature Specification: Tempo de execução da tarefa

**Created**: 2026-12-12 | **Status**: Implementado

**Input**: "calcular tempo de quando a tarefa entra no status fazendo e quando ela vai pro status finalizadas".

## Requisitos
- **FR-001** Registrar a **primeira** entrada em "Em andamento" (Kanban, seletor, edição ou criação). Pausar, bloquear ou reabrir não reinicia a contagem.
- **FR-002** Tempo de execução = conclusão − início, em tempo corrido. Enquanto em andamento, mostrar há quanto tempo.
- **FR-003** Exibir no detalhe da tarefa e no card do Kanban.
- **FR-004** Sem passagem por "Em andamento" (inclusive tarefas anteriores a esta entrega) não há tempo: nada é inventado.
- O campo manual "tempo realizado" não é alterado.

## Plano e tarefas
`Task.started_at` (migração só adiciona), propriedade `duration`/`duration_label`, detalhe e Kanban, testes em `apps/tasks/tests.py`. Feito.
