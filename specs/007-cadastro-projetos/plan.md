# Implementation Plan: Cadastro e configuração de projetos

**Branch**: `007-cadastro-projetos` | **Date**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

## Summary
Ampliar `WorkProject`, dar a ele sidebar e dashboard próprios, registrar repositórios/domínios/infraestrutura, ligar financeiro, épicos, anotações e compromissos ao projeto e integrar gerenciadores externos.

## Technical Context
Python/Django 5 + templates + HTMX; PostgreSQL (SQLite nos testes); `manage.py test`. Dependência nova: `cryptography` (aprovada). Sem filas nem SPA.

## Constitution Check
- §1 Simplicidade: ✅ sync manual e síncrona.
- §2 Segurança: ⚠️ **exige emenda**. A regra "segredos só via variáveis de ambiente" passa a: segredos **da aplicação** em ambiente; credenciais **de integração do usuário** criptografadas no banco com chave em ambiente (versão 1.2.0).
- §3 Domínios: ✅ app `integrations` depende de `workprojects`, `tasks`, `core`; nada depende dele além de URLs e do painel do projeto (via include de template), sem ciclo. Atualizar a lista de apps.
- §4, §5, §7, §8: ✅
- §6/§9 Design System: padrões `form`, `detail`, `list`, `settings`; layout de projeto; componentes existentes; só tokens. Cor e ícone do projeto são dados do usuário, aplicados como já é feito nos tipos de workspace. Componente novo previsto: navegação por seções do formulário (verificar antes se `navigation/tabs.html` basta).

## Project Structure
```text
apps/workprojects/  models, forms, views/urls, context, dashboard.py (novo), validators.py (novo)
apps/integrations/  models, crypto.py, providers/, sync.py, forms, views, urls, tests/
apps/{finance,epics,notes,calendar_app,core}/  campo work_project, filtros, sidebar
templates/workprojects/, templates/integrations/, components/navigation/sidebar_workproject.html
```

## Fases de entrega (cada uma utilizável e testada)
1. Cadastro e configurações (US1) — **MVP**
2. Sidebar e dashboard (US2)
3. Repositórios, domínios, infraestrutura (US3)
4. Orçamento e financeiro (US4)
5. Épicos, roadmap, anotações, calendário (US5)
6. Integrações: base → GitHub Issues → Trello → GitHub Projects → Ocara (US6)

## Roadmap Gantt (fase 6, FR-021 a FR-026)
- `apps/core/timeline.py`: função pura que recebe itens (nome, datas, progresso, estado) e devolve cabeçalho, linhas e posições. Sem modelos, usada pelo Roadmap e pela UI Gallery.
- `apps/epics/services.py` monta os itens de projetos, épicos e marcos, reaproveitando `WorkProject.progress` e `annotate()`.
- `apps/epics/views.py`: a rota `epics:roadmap` escolhe o nível pelo `current_project` (spec 006); a consulta de projetos filtra por dono e workspace.
- `templates/components/charts/roadmap_gantt.html` + classes `.neo-gantt*` (substituem `.neo-road*`); `neo.js` só posiciona a rolagem no dia atual. Sem migrações nem dependências.

## Riscos
- Mudar status/`OPEN_STATUSES` afeta listagem, seletor e dashboard: cobrir com testes.
- Financeiro: totais do workspace não podem mudar ao adicionar o vínculo.
- Filtro por projeto em épicos/roadmap/financeiro altera a spec 006 (avisos "dados do workspace inteiro" deixam de valer).
- Já há 1 teste falhando na `main`: `apps.meetings…test_filters_text_and_dates`.

## Complexity Tracking
| Desvio | Por quê | Alternativa rejeitada |
|---|---|---|
| App `integrations` | isola credenciais e chamadas externas | dentro de `workprojects`: mistura domínios |
