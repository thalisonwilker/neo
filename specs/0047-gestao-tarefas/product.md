---
name: product
description: PRD-lite da feature 0047 — Gestão de Tarefas do Espaço Trabalho.
alwaysApply: false
---

# Product — 0047-gestao-tarefas

> **Tier:** arquitetural · **Status:** aprovado · **Dono:** Thalyson Wilker
> Responde: **por quê** e **para quem**. Mantenha em 1 página.

## Problema
Atualmente, o Neo disponibiliza o cadastro estruturado, a listagem e as configurações modulares de Projetos (features 0044, 0045 e 0046), mas a camada de execução diária do Espaço Trabalho permanece inativa:
1. O item **Tarefas** na sidebar contextual do Espaço Trabalho está marcado como "Em breve", impedindo o acesso à gestão operacional centralizada.
2. Na página "Todos os Projetos" e na visão geral do Projeto, as ações e abas de tarefas estão desabilitadas ou inexistentes.
3. Os indicadores operacionais na Home do Espaço e na visão geral dos Projetos exibem valores vazios (`—`) por ausência de dados reais de tarefas.
4. Os usuários não têm como cadastrar, priorizar, transferir entre projetos, controlar prazos ou transicionar o status das atividades vinculadas a seus projetos ativos.

## Para quem
- **Desenvolvedor / Especialista Técnico:** precisa de um ponto central e ágil para consultar suas tarefas pendentes, mudar status rapidamente, transferir tarefas entre projetos e controlar prazos de entrega do seu dia a dia.
- **Líder Técnico / Gestor Solo:** precisa de visibilidade unificada de todo o volume de trabalho em andamento no Espaço, filtrando por projeto e identificando imediatamente tarefas bloqueadas, atrasadas ou concluídas e o percentual real de entrega.

## Resultado esperado / métrica de sucesso
- **Centralização:** 100% das tarefas do Espaço consolidadas em uma única rota (`/dashboard/espacos/<id>/tarefas`) com filtragem ágil por projeto, status e prioridade.
- **Confiabilidade dos Indicadores:** Contadores reais completos (Total, Pendentes, Em andamento, Bloqueadas, Concluídas, Canceladas, Atrasadas e Percentual de conclusão excluindo canceladas) sincronizados em tempo real no Dashboard do Espaço, em Todos os Projetos e na Visão Geral do Projeto.
- **Eficiência Operacional:** Cadastro rápido e idempotente de tarefas com auto-seleção de projeto contextual, alteração de status em 1 clique direto na listagem e transferência segura entre projetos elegíveis do mesmo Espaço.

## Goals
- Habilitar o acesso à gestão de tarefas via:
  - Sidebar contextual: **Home → Tarefas** (`/dashboard/espacos/<id>/tarefas`).
  - Listagem **Todos os Projetos**: botão/ação rápida **Tarefas** por projeto.
  - Visão geral do Projeto: aba **Tarefas** (sem apontar para links de configuração individual de projeto ainda não implementadas).
- Modal **Nova Tarefa** com campos: Projeto vinculado (obrigatório, apenas elegíveis), Título (1..150), Descrição (até 5000), Prioridade (default Normal), Status (default Pendente), Data de início, Prazo final e Estimativa de horas (0.00..9999.99).
- Suporte a idempotência via header `Idempotency-Key` (estratégia da feature 0044).
- Auto-seleção de projeto quando o cadastro for iniciado no contexto de um projeto.
- Exibir orientação clara caso não existam projetos elegíveis no Espaço, **preservando a listagem e manipulação de tarefas já existentes**.
- Permitir 5 status: `pendente`, `em_andamento`, `bloqueada`, `concluida` e `cancelada`, com alteração direta na tabela/listagem e controle auditável de `concluido_em`.
- Permitir transferência de tarefas exclusivamente entre projetos elegíveis do mesmo Espaço mediante confirmação explícita.
- Apresentar listagem compacta com pesquisa textual, paginação padronizada (página 1, padrão 20, max 100, reset ao filtrar), ordenação determinística e filtros.
- Calcular atraso com base na data civil do fuso horário oficial `America/Sao_Paulo` (tarefas sem prazo nunca atrasam).
- Garantir atualização imediata dos indicadores após criação, edição, transferência, status e exclusão.
- Preservar integridade e isolamento multi-tenant estrito no backend (Espaço 1:N Projetos 1:N Tarefas).

## Non-goals
- Visualização Kanban / Quadros de cartões arrastáveis.
- Subtarefas ou hierarquias aninhadas de tarefas.
- Dependências entre tarefas (bloqueios automáticos por predecessoras).
- Épicos e histórias de usuário.
- Tarefas recorrentes automáticas.
- Apontamento e controle efetivo de horas gastas (timesheet).
- Notificações automáticas ou alertas por e-mail/push.
- Integrações automáticas com repositórios Git (commits/branches/PRs vinculados).
- Agentes de IA atribuídos a tarefas.
- Telas de configurações individuais de projeto ainda inexistentes.
- Antecipação de tabelas ou migrações de módulos futuros.

## Riscos / premissas
- **Premissa relacional:** Toda Tarefa pertence obrigatoriamente a um Projeto do Espaço selecionado. O Espaço proprietário é inferido via Projeto, sem redundância de chaves.
- **Premissa de elegibilidade:** Apenas Projetos com `tarefas: true` e status em `('planejamento', 'em_andamento', 'pausado')` aceitam novos cadastros e transferências. Se o recurso for desabilitado ou o projeto for encerrado, tarefas existentes continuam acessíveis e editáveis.
- **Risco de integridade:** Tentativa de vincular ou transferir tarefa para projeto de outro Espaço. Mitigação: validação transacional estrita via ACL retornando 404 neutro.
