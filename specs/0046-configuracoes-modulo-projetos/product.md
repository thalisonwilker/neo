---
name: product
description: PRD-lite da feature 0046 — Configurações do módulo Projetos no Espaço Trabalho.
alwaysApply: false
---

# Product — 0046-configuracoes-modulo-projetos

> **Tier:** arquitetural · **Status:** em review · **Dono:** Thalyson Wilker
> Responde: **por quê** e **para quem**.

## Problema
Hoje, os padrões de novos Projetos (tipo, ciclo de vida, metodologia, prioridade e os 9 recursos modulares) são fixos no código (hardcoded da 0044). Além disso, não há mecanismos para:
1. Definir padrões customizados por Espaço Trabalho (ex.: um usuário focado em software precisa alterar os campos repetidamente a cada cadastro).
2. Monitorar e governar a alocação de horas semanais dos projetos contínuos em relação à meta semanal do Espaço (risco de sobrecarga sem visibilidade).
3. Personalizar a visibilidade padrão da listagem (ex.: ocultar concluídos ou cancelados sem precisar refazer filtros manuais em cada visita).
4. Estabelecer políticas formais de arquivamento de projetos encerrados ou inativos.

## Para quem
- **Engenheiro de Software / Dev Solo:** que deseja criar novos projetos rapidamente com suas preferências de módulos e metodologia pré-selecionadas.
- **Tech Lead / Gestor de Demandas:** que precisa balancear a meta semanal de horas do Espaço (ex.: 30h) com as metas dos projetos contínuos ativos, evitando sobrecarga de trabalho.

## Resultado esperado / métrica de sucesso
- **Tempo de cadastro de novos projetos:** Redução do tempo gasto ajustando opções manuais em novos cadastros (defaults personalizados).
- **Controle de capacidade de horas:** 100% de visibilidade do comprometimento de horas do Espaço vs Projetos com aplicação da política de alocação escolhida (Livre, Alerta, Restritiva).
- **Higiene e organização:** Listagem de projetos limpa e alinhada às preferências de visibilidade configuradas.

## Goals
- Habilitar o item **Configurações** na sidebar contextual do Espaço Trabalho sob o grupo **Projetos** (`/dashboard/espacos/<id>/projetos/configuracoes`).
- Organizar as preferências em 6 abas funcionais: **Geral**, **Recursos**, **Planejamento**, **Alertas**, **Visibilidade** e **Arquivamento**.
- Permitir configurar e persistir padrões cadastrais (tipo, ciclo, metodologia, prioridade) aplicados automaticamente na etapa 1 e 2 da feature 0044.
- Permitir configurar os 9 recursos modulares padrão para novos projetos (tabela `projeto_configuracoes`).
- Exibir painel de balanceamento de carga horária (meta do espaço vs soma de projetos contínuos ativos) e governança por política (Livre, Alerta, Restritiva) validada no backend.
- Persistir preferências de alertas de vencimento para projetos com prazo definido.
- Configurar status exibidos por padrão na listagem (0045).
- Definir políticas de arquivamento (concluídos, cancelados e inativos por N dias).

## Non-goals
- Edição individual de projetos existentes (escopo da próxima feature de gerenciamento de projeto).
- Transições manuais de status de projetos.
- Exclusão ou descarte de projetos.
- Disparo efetivo de e-mails/notificações push (mecanismo de mensageria ainda não implementado).
- Execução em lote do arquivamento automático (depende de agendador / worker em background).
- Implementação física dos módulos operacionais futuros (Tarefas, Finanças, etc.).

## Riscos / premissas
- **Premissa:** As alterações nas configurações globais afetam **apenas novos projetos** ou **critérios de visualização**, nunca modificando dados ou configurações de projetos existentes.
- **Risco:** Concorrência ao criar projeto contínuo sob política "Restritiva" de horas. Mitigação: validação transacional atômica no backend.
