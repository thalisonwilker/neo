# Contrato interno dos provedores (`apps/integrations/providers/`)

```python
class Provider:
    capabilities: set[str]          # {"create","update","due","priority"}
    def test(conn) -> None          # levanta ProviderError(mensagem sem segredos)
    def options(conn) -> dict       # listas/campos remotos para mapeamento
    def fetch(conn) -> list[RemoteTask]   # id, title, body, url, status, priority|None, due|None, updated_at|None
    def create(conn, task) -> RemoteTask
    def update(conn, link, task) -> RemoteTask
```
| Provedor | create | update | due | priority | status |
|---|---|---|---|---|---|
| GitHub Issues | sim | sim | não | não | open/closed |
| GitHub Projects | draft | campos mapeados | se mapeado | se mapeada | campo mapeado |
| Trello | sim | sim | sim | não | lista mapeada |
| Ocara | bloqueado até haver especificação | | | | |

Sincronização: comparar `synced_hash` com o estado local e remoto. Só remoto mudou → atualiza local. Só local → marca "a enviar". Ambos → `conflict`, o usuário escolhe. Ausente na origem (listagem completa, não truncada) → `removed`.

# Rotas (sob `/workspaces/<ws>/projetos/<pk>/`)
`editar/` (Configurações do projeto) · `objetivos/` · `repositorios/` · `dominios/` · `infraestrutura/` · `gerenciador/` (+ `testar/`, `sincronizar/`, POST) · `financeiro/`.
Demais itens da sidebar reutilizam as páginas do workspace com `?wp=<pk>`.
