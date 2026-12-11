# Neo — Trabalho, estudos, lazer e finanças. Sua vida organizada, a um comando de distância.

> **Compreenda seus sistemas. Seja dono das suas escolhas.**

<p align="center">
  <img src="https://raw.githubusercontent.com/thalisonwilker/neo/main/docs/assets/neo-logo.jpg" alt="Neo CLI Logo" width="240" style="border-radius: 20px;" />
</p>

<p align="center">
  <em>Um assistente pessoal para quem prefere o terminal à interface gráfica. Comece hoje pelo fluxo de desenvolvimento e escale suas automações em uma linha.</em>
</p>

<p align="center">
  <a href="https://github.com/thalisonwilker/neo/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://github.com/thalisonwilker/neo/actions/workflows/ci.yml/badge.svg?event=push&branch=main" alt="CI & Deploy" /></a>
  <a href="https://thalisonwilker.github.io/neo/"><img src="https://img.shields.io/endpoint?url=https://thalisonwilker.github.io/neo/coverage-badge.json" alt="Coverage" /></a>
  <a href="https://pypi.org/project/neo-cmd/"><img src="https://img.shields.io/pypi/v/neo-cmd?color=34D058" alt="Versão no PyPI" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.13+-34D058" alt="Python 3.13+" /></a>
  <a href="https://github.com/thalisonwilker/neo/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-34D058" alt="License: MIT" /></a>
</p>

O **Neo** (`neo-cmd`) é um assistente pessoal de linha de comando feito por dev, para devs que resolvem tudo pelo teclado. Desenvolvido em **Python 3.13** com **Typer** e **Rich**:

- **Disponível hoje:** integração unificada com **GitHub**, **Bitbucket Cloud** e **Shortcut** (`neo git` e `neo tasks`), abertura, aprovação, recusa e pesquisa de pull requests, orquestração do Google Antigravity CLI e esteiras SDD (`neo agent`), micro gerenciamento financeiro pessoal local (`neo fin`), quadros Kanban no terminal, saída estruturada via `--json` e credenciais protegidas no Keyring do SO.
- **No roadmap:** módulos para estudos, hobbies, lazer e acompanhamento avançado de PRs.

📚 **Documentação Completa:** **[thalisonwilker.github.io/neo](https://thalisonwilker.github.io/neo/)**

---

## Instalação

É necessário ter **Python 3.13 ou superior** e o [uv](https://docs.astral.sh/uv/) ou o [pipx](https://pipx.pypa.io/) instalado.

```bash
# Recomendado: instalar globalmente em ambiente isolado com uv ou pipx
uv tool install neo-cmd
# ou: pipx install neo-cmd
```

### Desenvolvimento Local

```bash
git clone https://github.com/thalisonwilker/neo.git
cd neo
uv sync
uv run neo --help
```

---

## Subir o backend (API)

A API do painel web é um serviço FastAPI com PostgreSQL, autenticada pelo [Clerk](https://clerk.com/). Há duas formas de subi-la, ambas a partir da raiz do repositório. Você precisa do Docker, das chaves da sua instância do Clerk e, na opção local, do `uv`.

### Opção 1: API e banco no Docker

Crie o arquivo de variáveis e preencha `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_SECRET_KEY` e `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`:

```bash
cp .env.compose.example .env.compose
```

A chave pública é do painel, mas o Compose a exige mesmo quando você sobe só a API ou o banco.

```bash
docker compose --env-file .env.compose up -d --build api
```

O `postgres` sobe junto e a API aplica as migrations ao iniciar. Ela fica em <http://localhost:8001>.

### Opção 2: API local, com recarga automática

Use esta opção para desenvolver. Suba só o banco (requer o `.env.compose` da opção 1):

```bash
docker compose --env-file .env.compose up -d postgres
```

Crie o `.env` (se já existir um, apenas acrescente as variáveis que faltam):

```bash
cp -n .env.api.example .env
```

No `.env`, preencha as variáveis do Clerk e troque a porta do banco de `5432` para `5433`, que é a publicada pelo Compose:

```bash
NEO_DATABASE_URL="postgresql+asyncpg://neo:neo@localhost:5433/neo"
```

Instale as dependências, aplique as migrations e inicie a API:

```bash
uv sync --extra api
```

```bash
uv run alembic upgrade head
```

```bash
uv run uvicorn neo.interfaces.api.app:app --port 8001 --reload
```

### Liberar o seu acesso

Só e-mails da Lista de permissão conseguem fazer o primeiro acesso. O comando usa o banco definido em `NEO_DATABASE_URL`, então siga o passo do `.env` da opção 2 mesmo que a API rode no Docker:

```bash
uv run neo api permitir voce@exemplo.com
```

### Conferir se está no ar

```bash
curl http://localhost:8001/health
```

A resposta é `200` quando a API e o banco estão no ar, e `503` se o banco não responder. A documentação interativa fica em <http://localhost:8001/docs>.

---

## Veja na Prática

```bash
# 1. Autentique seus provedores no Keyring do sistema operacional (entrada oculta)
neo git config set provider github
neo git config set api-key
neo git config set workspace minha-organizacao

# Configure também o Shortcut; o token é solicitado com entrada oculta
neo tasks config set

# Registre um repositório local e associe uma tarefa
neo git repo select /caminho/do/repositorio
neo git config set task 123
neo git branch list

# 2. Confira o diagnóstico do repositório local e das integrações
neo git status
neo git config get api-key

# 3. Navegue por workspaces, repositórios e commits (GitHub ou Bitbucket Cloud)
neo git config get workspace
neo git repo remote-list --limit 10
neo git commits search --query "fix" --limit 5

# Abra um pull request da branch atual ou pesquise pelo título
neo git pr open --base main --title "Adicionar busca" --description "Implementa a busca."
neo git pr search "busca"

# 4. Acompanhe a sprint, crie tasks, checklists e comentários no Shortcut
neo tasks resume
neo tasks create "Nova feature" -d "Descrição da tarefa"
neo tasks check add 2108 "Escrever testes unitários"
neo tasks check complete 2108 1001
neo tasks comment add 2108 "PR aberto para revisão"
neo tasks analyze 2108

# 5. Configure e inicie o agente de codificação (Google Antigravity CLI) e provedores SDD
neo config agent set command agy
neo config agent set model "Gemini 3.8 Flash"
neo config agent set sdd-provider spec-driven
neo agent status
neo agent setup --yes
neo agent run

# 6. Gerencie suas finanças pessoais em menos de 2 segundos direto do terminal
neo fin bank create nubank --name "Nubank Principal" --balance 1500.00
neo fin category create alimentacao --name "Alimentação" --type expense
neo fin category create salario --name "Salário" --type income
neo fin expense 45.90 "Almoço de trabalho" -a nubank -c alimentacao
neo fin income 5000.00 "Salário" -a nubank -c salario
neo fin balance
neo fin summary

# 7. Combine com --json e jq para criar scripts e automações
neo git repo remote-list --json | jq '.[] | {slug, main_branch}'
```

---

## Qualidade & Testes

```bash
uv run pytest --cov=neo     # Testes unitários e E2E (cobertura >= 80%)
uv run ruff check .         # Linter
uv run ruff format --check . # Verificação de formatação
uv run mypy src             # Checagem estática de tipos (strict)
```

---

## Licença

Distribuído sob a licença livre **MIT**. Consulte o arquivo [LICENSE](https://github.com/thalisonwilker/neo/blob/main/LICENSE) para mais detalhes.
