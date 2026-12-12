# Feature Specification: Concluir subtarefas junto com a tarefa

**Created**: 2026-12-12 | **Status**: Implementado

**Input**: "ao fechar uma tarefa que contém sub tarefas, perguntar se quer finalizar as subtarefas também".

## Requisitos
- **FR-001** Ao passar uma tarefa para **Concluída** (caixa de seleção, botão, seletor de status, Kanban ou edição) havendo subtarefas abertas em qualquer nível, perguntar se elas também devem ser concluídas, listando-as.
- **FR-002** A tarefa já fica concluída; "Manter em aberto" (ou Esc) não altera as subtarefas. A pergunta aparece uma vez.
- **FR-003** Subtarefas canceladas ou concluídas não contam. Subtarefa com dependência pendente fora do conjunto continua aberta, com aviso.
- **FR-004** Só o dono conclui; reabrir ou cancelar a tarefa não pergunta nada.
