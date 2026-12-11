# Neo — Gestão de Projetos e Produtividade

Django 5 · PostgreSQL · Templates + Tabler UI · HTMX · FullCalendar · Chart.js · Docker.

## Subir com Docker

```bash
cp .env.example .env     # edite DJANGO_SECRET_KEY e POSTGRES_PASSWORD
docker compose up -d --build
```
Acesse http://localhost:8000 (ou `WEB_PORT`) e crie sua conta em **Cadastro**. Migrations e `collectstatic` rodam no start do container (`docker/entrypoint.sh`).

Testes (dentro do container): `docker compose exec -e DJANGO_DEBUG=1 web python manage.py test`

## Desenvolvimento local (SQLite, sem Docker)
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
export DJANGO_DEBUG=1
.venv/bin/python manage.py migrate && .venv/bin/python manage.py runserver
.venv/bin/python manage.py test
```
Sem `POSTGRES_DB` definido, usa SQLite.

## Estrutura
`apps/` — `core`, `accounts`, `projects`, `tasks`, `calendar_app`, `notes`, `goals`, `analytics`, `dashboard`. Specs (GitHub Spec Kit) em `specs/` e `.specify/`.

## Segurança
Login obrigatório (middleware), dados isolados por `owner`, CSRF, Markdown sanitizado (nh3), segredos via ambiente. Em produção atrás de HTTPS use `DJANGO_SECURE_COOKIES=1`.
