---
name: product
description: PRD-lite da feature 0048 — Central de Prazos, Épicos e Reuniões do Espaço Trabalho.
alwaysApply: false
---

# Product — 0048-prazos-epicos-reunioes

> **Tier:** arquitetural · **Status:** aprovado · **Dono:** Thalyson Wilker
> Responde: **por quê** e **para quem**. Mantenha em 1 página.

## Problema
Após a implementação da Gestão de Tarefas (0047), a Home do Espaço Trabalho ainda possui 3 visões fundamentais desabilitadas ("Em breve" na navegação contextual):
1. **Prazos:** Tarefas com vencimento próximo ou atrasadas ficam dispersas na tabela geral, sem uma visão temporal consolidada por criticidade e urgência (hoje, semana, atrasadas).
2. **Épicos:** Projetos com dezenas de tarefas não possuem um agrupador tático (iniciativas/marcos macro) para medir o progresso agregado de entrega além do nível atômico da tarefa.
3. **Reuniões:** Alinhamentos diários, dailies, 1:1s e reuniões de planejamento não contam com um local no Espaço para registrar links de videochamada, pautas, atas e prazos acordados.

## Para quem
- **Desenvolvedor / Especialista Técnico:** precisa saber exatamente o que vence hoje ou nesta semana (Prazos) e ter acesso rápido aos links e pautas das reuniões do dia.
- **Líder Técnico / Gestor Solo:** precisa acompanhar o progresso macro das entregas através de Épicos e organizar a agenda e histórico de reuniões por projeto ou espaço.

## Resultado esperado / métrica de sucesso
- **Visibilidade Temporal:** 100% dos prazos de tarefas e projetos do Espaço visíveis em visão cronológica agrupada com indicadores em tempo real.
- **Gestão Macro com Épicos:** Capacidade de criar épicos, associá-los a projetos elegíveis e visualizar a barra de progresso percentual calculada automaticamente.
- **Centralização de Reuniões:** Registro simplificado de reuniões com link de chamada (Google Meet, Zoom, Teams), pauta/ata e status, com separação clara entre "Próximas" e "Histórico".

## Goals
- Habilitar no menu lateral da Home do Espaço Trabalho:
  - `Home → Prazos` (`/dashboard/espacos/<id>/prazos`).
  - `Home → Épicos` (`/dashboard/espacos/<id>/epicos`).
  - `Home → Reuniões` (`/dashboard/espacos/<id>/reunioes`).
- **Prazos:**
  - Visão consolidada de tarefas com prazo do Espaço, agrupadas por urgência (Atrasadas, Vence Hoje, Esta Semana, Próximos 30 dias).
  - Filtros rápidos por período e por projeto.
  - Indicadores no cabeçalho: Total com prazo, Atrasadas, Para hoje e Próximas da semana.
  - Ação rápida inline para concluir tarefas ou navegar para o projeto.
- **Épicos:**
  - CRUD básico de Épicos (Título 1..150, Descrição até 5000, Projeto vinculado, Status, Data Início, Data Alvo).
  - Associação opcional de tarefas a um épico (`tarefas.epico_id`).
  - Listagem com contagem de tarefas e progresso percentual ponderado.
- **Reuniões:**
  - CRUD de Reuniões (Título 1..150, Projeto opcional, Data/hora início e fim, Link da chamada, Pauta/Ata até 5000, Status: Agendada, Realizada, Cancelada).
  - Listagem com abas/seções "Próximas reuniões" e "Histórico / Realizadas".
  - Ação rápida para abrir o link da videochamada em nova aba e alternar status para Realizada.
- Preservar integridade referencial, contratos de segurança e isolamento multi-tenant estrito (404 neutro).

## Non-goals
- Sincronização bidirecional OAuth com Google Calendar, Microsoft Outlook ou Apple Calendar.
- Gravação de áudio, transcrição ou minutas automáticas com IA.
- Gráficos de Gantt avançados com cálculo de caminho crítico.
- Sub-épicos ou dependências bloqueantes entre épicos.
- Notificações push ou disparos de e-mail.

## Riscos / premissas
- **Fuso Horário:** Todas as operações com datas e horários devem respeitar a convenção oficial do projeto: `America/Sao_Paulo`.
- **Elegibilidade de Projetos:** Épicos vinculados a projetos seguem a regra de status ativo (`planejamento`, `em_andamento`, `pausado`).
- **Isolamento de Espaço:** Reuniões e Épicos pertencem estritamente ao Espaço Trabalho selecionado.
