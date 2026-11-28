---
name: product
description: PRD-lite da feature 0044 — fundação do domínio de Projetos e jornada de cadastro em quatro etapas no Espaço Trabalho.
alwaysApply: false
---

# Product — Cadastro de Projetos no Espaço Trabalho

> **Tier:** arquitetural · **Status:** aprovado (28/11/2026) · **Dono:** Thalyson
> Responde: **por quê** e **para quem**.

## Problema
Os Espaços do painel (especialmente **Trabalho**) já contam com criação persistida, dashboard contextual e navegação dedicada (features 0040–0043), mas ainda não possuem a entidade central **Projeto**. Hoje o item **Projetos → Criar novo Projeto** está marcado como `"Em breve"`, impedindo o Usuário de estruturar iniciativas com prazo definido ou evolução contínua, escolher metodologia e declarar quais módulos desejaria ativar no contexto do Espaço Trabalho.

## Para quem
Usuário autenticado do painel web do Neo (atualmente o mantenedor liberado pela lista de permissão), que concluiu o Primeiro acesso e possui ao menos um Espaço do tipo **Trabalho**.

## Resultado esperado / métrica de sucesso
- Permitir cadastrar um Projeto mínimo (informando apenas o nome) em menos de 20 segundos, ou um Projeto completo em 4 etapas em menos de 60 segundos.
- Persistir Projeto e configuração modular de recursos de forma atômica, sem exigir vinculação prévia a provedores Git ou Clientes.
- Exibir imediatamente a visão geral real do Projeto após o cadastro, preservando a navegação e a sidebar do Espaço Trabalho.
- Métrica: taxa de criação persistida (`201 Created`) sem abandono por campos obrigatórios artificiais · Baseline: 0 (módulo inexistente) → Alvo: jornada 4 etapas funcional com cobertura de testes > 90%.

## Goals
- Habilitar **Projetos → Criar novo Projeto** exclusivamente na sidebar do Espaço **Trabalho** autorizado.
- Estruturar o agregado **Projeto** desacoplado de Git e Clientes, suportando ciclos de vida **Prazo definido** e **Evolução contínua** com status inicial **Planejamento**.
- Entregar formulário progressivo acessível e responsivo em 4 etapas: (1) Identificação, (2) Planejamento, (3) Configuração de recursos e (4) Revisão e criação.
- Persistir Projeto e preferências dos 9 recursos na API FastAPI + PostgreSQL em operação única e transacional, com proteção contra submissões duplicadas.
- Disponibilizar a página de visão geral pós-criação com dados reais, tratamento neutro `"Sem prazo definido"` e estrutura preparada para futuras abas.

## Non-goals
- Listagem completa de Projetos (`Todos os Projetos`), edição, exclusão, transição de status ou arquivamento.
- Implementação operacional de Tarefas, Épicos, Roadmap, Controle de horas, Documentação, Controle financeiro, Clientes, Agentes/Skills ou Workflows/Automações.
- Autenticação, vinculação ou sincronização com provedores Git (GitHub, GitLab, Bitbucket, self-hosted), commits, PRs ou deploys.
- Provisionamento automático ou simulação de entidades ao marcar preferências de recursos na Etapa 03.
- Alteração dos tipos **Estudos**, **Hobbies** e **Pessoal**.
- Listagem completa de Projetos (`Todos os Projetos`, próxima feature). Nota: o indicador `Projetos ativos` no dashboard do Espaço passa a refletir a contagem real persistida (sem valores fictícios).

## Riscos / premissas
- Premissa: a jornada nasce exclusiva para Espaços do tipo `trabalho`, mantendo os demais tipos inalterados nesta entrega.
- Premissa: o desacoplamento entre `Projeto`, `Cliente` e `Repositório` evita migrações destrutivas quando `Clientes` e `Entregas → Git` forem implementados.
- Risco: divergência entre validação do wizard (frontend) e regras de ciclo de vida no backend; mitigado com regras puras espelhadas e validação estrita no domínio/API.
- Risco: regressão nos contratos de disponibilidade/organização da sidebar (`0041`–`0043`); mitigado garantindo que subrotas de Projeto mantenham o Espaço Trabalho ativo e destaquem o item corrente.
