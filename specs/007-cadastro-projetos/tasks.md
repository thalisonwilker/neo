# Tasks: Cadastro e configuração de projetos

**Input**: spec.md, plan.md, research.md, data-model.md, contracts/. Testes são obrigatórios (constituição §4). `[P]` = paralelizável.

## Fase 1 — Preparação
- [x] T001 Emendar `.specify/memory/constitution.md` (§2 credenciais de integração; §3 app `integrations`; versão 1.2.0)
- [x] T002 [P] Criar `docs/backlog.md`: documentação e recursos (campos e categorias da seção 10), módulos dinâmicos, templates, dashboards, comunicação, equipes, Git avançado, arquitetura de dados
- [x] T003 [P] Corrigir ou registrar a falha preexistente em `apps/meetings/tests.py::test_filters_text_and_dates`

## Fase 2 — US1 Cadastro e configurações (P1, MVP)
- [x] T004 Testes em `apps/workprojects/tests.py`: obrigatórios, slug, status, ciclo de vida, isolamento, restaurar arquivado
- [x] T005 Ampliar `apps/workprojects/models.py` + migração de esquema e de dados (slug, tipo "Outro")
- [x] T006 Atualizar `OPEN_STATUSES` (`context.py`), `GROUPS` (`views.py`) e cards em `apps/projects/views.py`
- [x] T007 Formulário em seções (`forms.py`, `templates/workprojects/form.html`) com preview Markdown, tags, cor e ícone
- [x] T008 Criação rápida com tipo (`_quick_form.html`); favorito na listagem
- [x] T009 Página "Configurações do projeto" (`templates/workprojects/settings.html`) e "Objetivos e escopo"

## Fase 3 — US2 Navegação e dashboard (P1)
- [x] T010 Testes de sidebar, "Voltar" e cards ocultos quando vazios
- [x] T011 `components/navigation/sidebar_workproject.html` + `apps/core/context_processors.py`
- [x] T012 `apps/workprojects/views.py` e `templates/workprojects/detail.html` (sem `dashboard.py`: o volume não justificou um módulo)
- [x] T013 Atualizar `specs/006-contexto-de-projeto/spec.md` e `docs/design-system/navigation.md`

## Fase 4 — US3 Recursos (P2)
- [ ] T014 Testes: CRUD, isolamento, principal único e recusa de segredos prontos; faltam renovações no calendário
- [x] T015 `validators.py` (URL http/https sem credencial; segredos evidentes)
- [x] T016 Modelos Repository, Domain, Resource + migração
- [x] T017 [P] Telas de repositórios — entregue como seção das configurações (FR-027), sem rota própria
- [x] T018 [P] Telas de domínios e URLs — entregue como seção das configurações (FR-027), sem rota própria
- [x] T019 [P] Telas de infraestrutura e stack — entregue como seção das configurações (FR-027), sem rota própria
- [ ] T020 Renovações no feed (`apps/calendar_app/views.py`) e cards do dashboard

- [x] T046 Cadastro e configurações em passos (FR-027); itens editados nas próprias seções; orçamento inicial e máximo

## Fase 5 — US4 Financeiro (P2)
- [x] T021 Testes de isolamento financeiro por projeto (orçamento inicial/máximo e alerta seguem em T024)
- [x] T022 `work_project` em lançamento, recorrência e parcelamento; herança nas ocorrências; import/export
- [x] T023 Campo de projeto nos formulários e filtro por `wp` nas páginas financeiras
- [x] T024 Painel financeiro do projeto com orçamento e alerta (na página do projeto e na visão financeira filtrada por ele, sem rota própria)
- [ ] T025 Gerar despesa recorrente a partir de domínio/recurso (uma por item)

## Fase 6 — US5 Épicos, anotações, calendário (P2)
- [x] T026 Testes de invariantes (épico × tarefa × projeto) e filtros
- [x] T027 `work_project` em Epic, Milestone, Note, Event + migrações
- [x] T028 Formulários, filtros de épicos/roadmap/anotações/calendário e avisos de `scope_note`

- [x] T041 Linha do tempo pura em `apps/core/timeline.py` (posições, evolução contínua, datas ausentes)
- [x] T042 Roadmap em dois níveis: projetos no workspace; épicos e marcos no projeto
- [x] T043 Componente `roadmap_gantt.html`, CSS com tokens, rolagem até hoje, documentação e UI Gallery
- [x] T044 Testes funcionais, de isolamento e de conformidade visual do Roadmap
- [x] T045 Verificação visual: claro/escuro, 390px, teclado

## Fase 7 — US6 Integrações (P3)
- [ ] T029 `cryptography` em `requirements.txt`; `NEO_CREDENTIALS_KEY` em `.env.example` e compose
- [ ] T030 App `apps/integrations`: modelos, `crypto.py`, testes (token nunca exibido/logado; chave ausente)
- [ ] T031 `sync.py` com provedor falso: duplicação, conflito, removido, falha parcial
- [ ] T032 Tela do gerenciador (configurar, testar, mapear, sincronizar, desconectar); origem em lista, Kanban e detalhe da tarefa
- [ ] T033 Provedor GitHub Issues (HTTP simulado nos testes; ignora PRs)
- [ ] T034 Provedor Trello
- [ ] T035 Provedor GitHub Projects (antes: confirmar paginação, campo de data e edição de draft na referência oficial)
- [ ] T036 Provedor Ocara — **BLOQUEADA**: aguarda especificação oficial dos endpoints
- [ ] T037 Indicadores do gerenciador no dashboard do projeto

## Fase 8 — Acabamento
- [ ] T038 Design system: docs, UI Gallery se houver componente novo, `apps/core/tests_design_system.py`
- [ ] T039 390px, claro/escuro, teclado, estados vazio/erro
- [ ] T040 Suíte completa, `docker compose up -d --build web`, roteiro do quickstart

## Dependências
Fase 1 → 2 → 3. Fases 4, 5 e 6 dependem da 2 (T020 e T025 dependem de T016). Fase 7 depende da 2 e de T001.
**MVP**: fases 1–3.
