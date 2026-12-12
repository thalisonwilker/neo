# Data model

Todas as entidades novas herdam `OwnedModel`. Migrações só **adicionam**.

## workprojects.WorkProject (ampliado)
`slug` (único por workspace, preenchido em migração de dados) · `kind` (tipo, padrão `other`) · `summary` (≤255) · `description` (já existe; passa a Markdown) · `color` · `icon` · `tags` M2M core.Tag · `status` + `idea`, `blocked` (`planned` ganha rótulo "Planejamento"; max_length já suporta) · `favorite` · `archived` (mantido) · `objective`, `context`, `scope`, `expected_results`, `success_criteria`, `constraints`, `risks` · `ongoing` · `stack` · `budget_initial`, `budget_max` (14,2, nulos).
Regras: `ongoing` ⇒ sem `due_date` obrigatório e `is_late` falso; `due_date ≥ start_date`; `budget_max ≥ budget_initial`.
`idea` e `blocked` entram em `OPEN_STATUSES`, nos grupos da listagem e nos cards do workspace (`blocked` em Inativos).

## workprojects (novos; FK `work_project` CASCADE)
- **Repository**: name, provider(github|bitbucket|none), url, owner_name, default_branch, description, purpose, is_primary.
- **Domain**: name, domain, url, purpose, environment, registrar, dns_provider, renewal_date, renewal_cost, auto_renew, is_primary, recurrence→finance.FinancialRecurrence (SET_NULL).
- **Resource**: name, kind, provider, environment, address, description, cost, billing_period, renewal_date, status(active|inactive|planned|retired), recurrence (SET_NULL).
- Unicidade condicional: um `is_primary` por projeto em Repository e Domain.

Até a US6, `task_provider`, `task_url` e `task_ref` ficam no próprio WorkProject; a migração para `TaskConnection` acompanha a integração. Nos itens (Repository, Domain, Resource) nenhum campo é obrigatório: o nome é deduzido.

## Vínculo `work_project` (nulo, SET_NULL)
epics.Epic, epics.Milestone, notes.Note, calendar_app.Event, finance.FinancialTransaction, FinancialRecurrence, FinancialInstallment.
Invariantes: projeto do mesmo workspace do registro; tarefa em épico com projeto herda o projeto se vazia e é recusada se for de outro; ocorrências herdam o projeto da recorrência/parcelamento.

## integrations (app novo)
- **TaskConnection** (1–1 com WorkProject): provider, url, external_ref, credential (criptografada), config (JSON: mapeamentos), state(untested|ok|error), last_error (sem segredos), last_synced_at.
- **ExternalTaskLink** (1–1 com tasks.Task): connection, external_id, url, external_status, external_priority, remote_updated_at, synced_hash, state(synced|conflict|removed). Único `(connection, external_id)`.
