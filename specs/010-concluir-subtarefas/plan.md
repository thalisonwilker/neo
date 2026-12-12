# Implementation Plan

A pergunta é feita no servidor, para valer em todos os caminhos de conclusão: a view guarda o id na sessão e a próxima página (`app_shell`, tag `subtasks_prompt`) abre um `<dialog>` existente do design system. O Kanban recarrega quando há o que perguntar. Sem migrações nem dependências.
