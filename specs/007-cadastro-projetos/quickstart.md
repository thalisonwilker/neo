# Validação
1. `DJANGO_DEBUG=1 .venv/bin/python manage.py test`
2. Criar projeto só com nome e tipo; conferir os projetos antigos.
3. Cadastrar domínio com renovação e vê-lo no calendário.
4. Orçamento máximo 100 + despesa liquidada 100 → alerta; novo lançamento continua permitido.
5. Gerar chave: `python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"` → `NEO_CREDENTIALS_KEY`.
6. Conectar um repositório de teste, sincronizar duas vezes, conferir que não duplica.
7. 390px, temas claro e escuro. `docker compose up -d --build web` (porta 8765).
