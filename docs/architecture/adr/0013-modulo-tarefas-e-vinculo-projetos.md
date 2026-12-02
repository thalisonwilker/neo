---
name: adr-0013
description: Bounded context Tarefas com vínculo obrigatório a Projeto elegível, sem duplicação de espaco_id, idempotência e visualização híbrida Lista/Kanban.
alwaysApply: false
---

# ADR-0013: Módulo de Tarefas, Vínculo Obrigatório a Projetos e Visão Híbrida Lista/Kanban

- **Status:** aceito
- **Data:** 2026-11-29
- **Decisores:** Thalyson Wilker (mantenedor do Neo)

## Contexto
A feature 0047 implementa a gestão operacional centralizada de **Tarefas** na Home do **Espaço Trabalho**. O sistema necessitava de um backlog transparente e auditável de execução diária, permitindo que todas as tarefas pertencessem obrigatoriamente a um Projeto existente e elegível do Espaço selecionado, garantindo isolamento multi-tenant estrito, controle temporal de atraso baseado no fuso civil oficial (`America/Sao_Paulo`, UTC-3), resiliência por idempotência e suporte a visualização tanto em lista compacta com status inline quanto em quadro Kanban por colunas de status.

## Decisão
1. **Novo Bounded Context `Tarefas`:** isolado em `src/neo/domain/tarefas/` e `src/neo/application/tarefas/`, comunicando-se com `Projetos` através da porta ACL `LeitorDeProjetosParaTarefas` e com `Identidade` por `LeitorDeEspacoParaProjetos`.
2. **Vínculo Obrigatório a Projeto (`projeto_id NOT NULL`):** nenhuma tarefa pode existir sem um projeto. O pertencimento ao Espaço é derivado exclusivamente através do Projeto (`tarefas JOIN projetos ON tarefas.projeto_id = projetos.id WHERE projetos.espaco_id = :espaco_id`), evitando redundância estrutural de colunas `espaco_id` e inconsistências relacionais.
3. **Elegibilidade Condicional:** novos cadastros e transferências exigem que o Projeto possua `tarefas: true` e status ativo (`planejamento`, `em_andamento` ou `pausado`). Tarefas pré-existentes em projetos desabilitados permanecem consultáveis, editáveis e auditáveis.
4. **Ciclo de Vida de `concluido_em`:** gravado automaticamente como `timestamp UTC` na transição ou criação para `concluida`; limpo para `null` ao sair desse status; rigorosamente preservado quando o status não for alterado durante edições parciais.
5. **Cálculo Civil de Atraso:** apurado comparando `prazo_final < hoje` onde `hoje` é a data civil oficial em `America/Sao_Paulo`. Tarefas concluídas, canceladas ou sem prazo final nunca contam como atrasadas.
6. **Interface Híbrida (Lista Compacta + Quadro Kanban):** a Home de Tarefas oferece alternador de visualização permitindo tanto a tabela de alta densidade informativa com edição inline quanto o quadro Kanban de 5 colunas com drag-and-drop e ações rápidas.

## Alternativas descartadas
- **Coluna redundante `espaco_id` em `tarefas`:** aumentaria o risco de descompasso relacional em que a tarefa apontaria para um projeto de um espaço e um `espaco_id` de outro.
- **Permitir tarefas órfãs (sem projeto):** violaria a regra de negócio central que define projetos como a espinha dorsal de alocação de tempo e recursos do Espaço Trabalho.
- **Cálculo de atraso dependente do timezone do cliente:** causaria divergências e relatórios inconsistentes entre membros do time.

## Consequências
- **+** Integridade referencial garantida pelo banco de dados com deleção em cascata segura (`ON DELETE CASCADE`).
- **+** Zero tarefas órfãs e total isolamento multi-tenant.
- **+** Flexibilidade visual completa para o usuário operacional (Lista e Kanban).
- **−** Consultas de agregação e contagem exigem `JOIN` obrigatório com a tabela `projetos`.
