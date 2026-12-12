# Research (documentação oficial lida em 2026-12-11)

## GitHub Issues — REST
- `Authorization: Bearer`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2026-03-10`.
- `GET/POST /repos/{owner}/{repo}/issues`, `GET/PATCH …/{number}`; filtros `state`, `since`; `per_page` ≤ 100, cabeçalho `link`.
- A listagem inclui PRs: descartar itens com `pull_request`.
- Sem prazo nem prioridade nativos: **não mapear**. Status = open/closed. Labels sem permissão de escrita são ignoradas em silêncio.
- Token: fine-grained com `Issues: read/write`.
- Limites: 5.000/h; secundários (80 criações/min); respeitar `retry-after` e `x-ratelimit-*`.

## GitHub Projects v2 — GraphQL
- `POST https://api.github.com/graphql`; escopos `read:project` / `project`.
- Projeto por `user|organization(login){ projectV2(number) }`; campos `fields` (single select com opções); itens `items` com `fieldValues`.
- Criar: `addProjectV2DraftIssue`; atualizar campo: `updateProjectV2ItemFieldValue` (não cria e atualiza na mesma chamada).
- Projeto de **usuário** exige PAT clássico (fine-grained não suportado).
- Status, prioridade e prazo são campos configuráveis: o usuário escolhe o mapeamento.
- **Verificar na referência antes de codar**: paginação por cursor, gravação de campo de data, edição de draft issue.

## Trello — REST
- `https://api.trello.com/1`; credenciais no cabeçalho `Authorization: OAuth oauth_consumer_key="…", oauth_token="…"` (nunca na URL).
- `GET /boards/{id}`, `/boards/{id}/lists`, `/boards/{id}/cards`; `POST /cards` (`idList` obrigatório); `PUT /cards/{id}` (`name`, `desc`, `due`, `idList`, `closed`).
- Sem prioridade nativa. Status = lista (mapeamento escolhido pelo usuário). Máx. 1.000 cards por requisição.
- Limites: 300/10s por chave, 100/10s por token; 429.
- **Verificar**: `dueComplete` no PUT.

## Ocara
Nenhuma especificação de endpoints encontrada (projetos locais, Postman e web). Há um conector MCP, que descreve ferramentas, não um contrato HTTP. **Bloqueado** até o usuário fornecer a documentação (OpenAPI ou URL) e a forma de autenticação.

## Decisões técnicas
| Tema | Decisão | Alternativa rejeitada |
|---|---|---|
| Credenciais | Fernet (`cryptography`), chave `NEO_CREDENTIALS_KEY` | Texto puro; derivar de `SECRET_KEY` (rotação acoplada) |
| HTTP | `urllib` padrão, timeout 15s, hosts fixos, sem redirect para outro host | Pacote novo |
| Sync | Síncrona, manual, limitada a 1.000 itens | Fila/worker (constituição §1) |
| Tarefa externa | `Task` comum + vínculo 1–1 | Tabela paralela (perderia Kanban, calendário e progresso) |
| Arquivado | Mantém o booleano `archived`; "Arquivado" no seletor só o liga | Sobrescrever `status` (perde o anterior) |
| Stack | Texto separado por vírgulas | Catálogo de tecnologias |
