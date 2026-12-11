---
name: guia-backend
description: Como subir a API, o banco e o painel do Neo, no Docker ou localmente.
alwaysApply: false
---

# Subir o backend e o painel

A API do painel é um serviço FastAPI com PostgreSQL, e as contas são do próprio Neo. Rode os comandos na raiz do repositório. Você precisa do Docker e, na opção local, do `uv` e do Node.js.

## Opção 1: tudo no Docker

```bash
cp .env.compose.example .env.compose
```

```bash
docker compose --env-file .env.compose up -d --build
```

O painel fica em <http://localhost:3100> e a API em <http://localhost:8001>. A API aplica as migrations ao iniciar.

## Opção 2: API local, com recarga automática

Suba só o banco:

```bash
docker compose --env-file .env.compose up -d postgres
```

Crie o `.env` (se já existir um, apenas acrescente as variáveis que faltam):

```bash
cp -n .env.api.example .env
```

No `.env`, troque a porta do banco de `5432` para `5433`, que é a publicada pelo Compose. Depois:

```bash
uv sync --extra api
```

```bash
uv run alembic upgrade head
```

```bash
uv run uvicorn neo.interfaces.api.app:app --port 8001 --reload
```

E o painel, em outro terminal:

```bash
cd web && npm ci && npm run dev -- -p 3100
```

## Criar a sua conta

Abra <http://localhost:3100/auth/sign-up>. A conta só entra depois que o e-mail é confirmado.

Em desenvolvimento, com `NEO_EMAIL_CONSOLE=true` e sem servidor SMTP, o link de confirmação aparece no log da API:

```bash
docker compose --env-file .env.compose logs api
```

## Variáveis

| Variável | Para que serve |
|---|---|
| `NEO_PAINEL_URL` | Endereço do painel no navegador; valida a origem dos pedidos e monta os links dos e-mails |
| `NEO_COOKIE_SECURE` | `false` somente em HTTP local |
| `NEO_SMTP_HOST`, `NEO_SMTP_PORT`, `NEO_SMTP_USUARIO`, `NEO_SMTP_SENHA`, `NEO_SMTP_REMETENTE`, `NEO_SMTP_STARTTLS` | Servidor de e-mail |
| `NEO_EMAIL_CONSOLE` | Escreve os e-mails no log; nunca em produção |
| `NEO_API_INTERNAL_URL` | Endereço da API visto pelo servidor do painel |

## Conferir se está no ar

```bash
curl http://localhost:8001/health
```

`200` quando a API e o banco estão no ar, `503` se o banco não responder. A documentação interativa fica em <http://localhost:8001/docs>.
