# Plano de Implementação

## Arquitetura
Monólito Django 5 + PostgreSQL 16. Templates server-side com Tabler (CDN, versão fixada), HTMX para interações parciais, FullCalendar e Chart.js via CDN. Gunicorn + WhiteNoise em Docker.

```
config/            settings, urls, wsgi
apps/core          modelos abstratos (OwnedModel), Tag, Activity, mixins, busca global, templatetags
apps/accounts      cadastro/login/perfil, sinal que cria tipos padrão
apps/projects      ProjectType, Project
apps/tasks         Task (subtarefas via parent), ChecklistItem, recorrência, Kanban
apps/calendar_app  Event + feed JSON do FullCalendar   (label: agenda)
apps/notes         Note (Markdown)
apps/goals         Goal
apps/analytics     consultas de métricas + endpoints JSON
apps/dashboard     Home
templates/ static/
```
Obs.: o app do calendário chama-se `calendar_app` para não colidir com o módulo `calendar` da stdlib.

## Modelagem
- **OwnedModel** (abstrato): `owner FK User`, `created_at`, `updated_at`; manager `.for_user(user)`.
- **Tag**(owner, name, unique por owner). M2M em Project, Note.
- **ProjectType**(owner, name, description, color, icon, archived).
- **Project**(owner, name, description, type FK, status, priority, start_date, due_date, ongoing, tags M2M). `progress` calculado.
- **Task**(owner, title, description, project FK null, parent FK self null, status, priority, due_date, completed_at, recurrence {none,daily,weekly,monthly,yearly}, recurrence_interval, position).
- **ChecklistItem**(task FK, text, done, position).
- **Event**(owner, title, description, start, end, all_day, project FK null).
- **Note**(owner, title, body_md, favorite, project FK null, task FK null, tags).
- **Goal**(owner, title, description, due_date, status, target_value, current_value, unit, projects M2M, tasks M2M). `progress` = valor/alvo, ou % dos vinculados quando sem alvo.
- **Activity**(owner, verb, description, project FK null, created_at) — histórico, gravado por services.

## Segurança
`OwnedQuerysetMixin` em todas as views; formulários limitam FKs ao usuário; `LoginRequiredMixin` global via middleware; Markdown passa por `markdown` + `nh3`.

## Fases
1. Fundação (Docker, settings, base template, core) 2. Accounts 3. Tipos 4. Projetos 5. Tarefas 6. Dashboard 7. Calendário 8. Notas 9. Metas 10. Métricas.
