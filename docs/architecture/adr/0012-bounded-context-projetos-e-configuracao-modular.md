---
name: adr-0012
description: Novo bounded context Projetos desacoplado de Git e Clientes, com configuração 1:1 normalizada e idempotência por chave e hash.
alwaysApply: false
---

# ADR-0012: Bounded Context Projetos, Configuração 1:1 e Idempotência

- **Status:** aceito
- **Data:** 2026-11-28
- **Decisores:** Thalyson Wilker (mantenedor do Neo)

## Contexto
A feature 0044 inicia o primeiro módulo operacional de gestão dentro do **Espaço Trabalho**: o cadastro e a modelagem de **Projetos**. Um Projeto pode seguir ciclo de vida de **Prazo definido** ou **Evolução contínua** (SaaS, ERP, produtos vivos) e preparar preferências modulares futuras (Tarefas, Épicos, Roadmap, Horas, Documentação, Financeiro, Git e Deploys, Agentes e Skills, Workflows e Automações) sem acoplamento antecipado com provedores Git ou Clientes.

## Decisão
1. **Novo Bounded Context `Projetos`:** isolado em `src/neo/domain/projetos/` e `src/neo/application/projetos/`, comunicando-se com `Identidade` apenas pela porta ACL `LeitorDeEspacoParaProjetos` (evitando acoplar o agregado `Usuario`/`Espaco` ao crescimento operacional de Projetos).
2. **Tabela normalizada 1:1 `projeto_configuracoes`:** separa os 9 booleanos de preferências modulares da tabela `projetos`, mantendo integridade por `FK ON DELETE CASCADE` e extensibilidade sem `JSONB`.
3. **Independência estrita de Git e Clientes:** `projetos` não armazena URLs, branches, tokens Git nem dependência obrigatória de Clientes. Vínculos futuros serão adicionados por tabelas próprias (`Clientes` e `Entregas → Git`) sem migrations destrutivas.
4. **Idempotência por `Idempotency-Key` + `hash_idempotencia` (SHA-256):** garante `UniqueConstraint("espaco_id", "chave_idempotencia")`; reenvio com mesma chave e payload idêntico devolve `200 OK` (sem duplicar), enquanto reuso da chave com payload distinto devolve `409 Conflict` (`idempotencia_conflitante`).

## Alternativas descartadas
- **Guardar Projetos dentro do agregado `Usuario` / `Identidade`:** inflaria `GET /v1/me` e violaria a fronteira de consistência.
- **Coluna `JSONB` ou colunas booleanas na própria tabela `projetos`:** perderia tipagem SQL uniforme entre PostgreSQL e SQLite dos testes ou poluiria `projetos`.
- **Acoplar campos de repositório Git em `projetos`:** impediria projetos multi-repositório ou sem Git.

## Consequências
- **+** Domínio limpo, isolado, transacional e extensível sem retrabalho de banco.
- **+** Diferenciação segura entre `404 espaco_nao_encontrado` (sidebar oculta) e `404 projeto_nao_encontrado` (sidebar preservada em Espaço válido).
- **−** Requer `selectinload`/`JOIN` na leitura do Projeto e adição de tabela na migration `0003`.
