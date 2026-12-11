---
name: design
description: Design da feature 0052 — sessão opaca no banco, cookie HttpOnly e painel como intermediário da API.
alwaysApply: false
---

# Technical Design Doc — Autenticação própria

> **Tier:** arquitetural · **Status:** aprovado · **Data:** 2026-12-10
> Product: [product.md](product.md) · Spec: [spec.md](spec.md) · Domínio: [domain.md](domain.md)

## Design proposto

```mermaid
sequenceDiagram
    participant N as Navegador
    participant W as Painel (Next.js)
    participant A as API (FastAPI)
    N->>W: POST /api/neo/v1/auth/entrar
    W->>A: repassa o pedido
    A-->>W: Set-Cookie neo_sessao (HttpOnly)
    W-->>N: repassa o cookie
    N->>W: GET /api/neo/v1/me (com cookie)
    W->>A: repassa com o cookie
    A-->>N: dados do Usuário
```

- **Sessão:** token aleatório de 256 bits. O banco guarda só o SHA-256. Validade de 30 dias, revogável.
- **Cookie:** `neo_sessao`, `HttpOnly`, `SameSite=Lax`, `Secure` ligado por padrão (`NEO_COOKIE_SECURE=false` em HTTP local).
- **Intermediário:** um route handler do painel repassa `/api/neo/*` para `NEO_API_INTERNAL_URL`, lida em tempo de execução. O navegador fala só com o painel.
- **CSRF:** a API recusa métodos de escrita com `Origin` fora de `NEO_PAINEL_URL`.
- **Senha:** Argon2id.
- **Confirmação:** exige o token do link e a senha da conta; o token só é gasto quando a senha confere (evita sequestro por cadastro antecipado).
- **E-mail:** porta `EnviadorDeEmail`, com adapter SMTP e adapter de console para desenvolvimento.
- **Limite de tentativas:** contado no banco, por e-mail.

### Rotas
`POST /v1/auth/{cadastro,confirmar-email,entrar,sair,esqueci-senha,redefinir-senha,trocar-senha}`. As demais rotas `/v1/*` passam a ler o cookie.

### Dados
Migration `0009`: apaga os Usuários e tudo que depende deles; troca `clerk_user_id` por `senha_hash` e `email_confirmado_em`; e-mail único; cria `sessoes`, `tokens_de_conta` e `tentativas_de_entrada`; remove `emails_autorizados`.

## Cobertura dos 5 eixos
1. **Stack:** entra `argon2-cffi`; saem `@clerk/*` e `pyjwt`. SMTP pela biblioteca padrão.
2. **Arquitetura:** portas novas em `domain/identidade`; adapters em `infrastructure/`. Saem `infrastructure/clerk/` e `IdentidadeExterna`.
3. **Infra:** variáveis `NEO_PAINEL_URL`, `NEO_API_INTERNAL_URL`, `NEO_COOKIE_SECURE`, `NEO_SMTP_*`. CORS deixa de ser necessário. Reversão: voltar o código; os dados apagados não voltam.
4. **Qualidade:** um teste por AC; testes de segurança para token reutilizado, expirado e enumeração de contas.
5. **Observabilidade:** eventos de cadastro, entrada, falha e redefinição, com e-mail mascarado e sem senha ou token.

## Alternativas consideradas
| Alternativa | Prós | Contras | Escolha |
|---|---|---|---|
| Sessão opaca no banco | Revogação imediata, simples | Uma consulta por pedido | Escolhida |
| JWT próprio | Sem consulta | Revogação e rotação de chaves | Não |
| Auth.js no painel | Menos código de tela | Usuários divididos entre painel e API | Não |
| Cookie direto na API, sem intermediário | Menos uma camada | Exige mesmo domínio e CORS com credenciais | Não |

## Riscos
| Risco | Mitigação |
|---|---|
| Código sensível próprio | Argon2id, tokens com hash, testes de segurança e `/security-review` antes do merge |
| Cadastro aberto atrai abuso | Confirmação de e-mail e limite de pedidos |
| SMTP indisponível | Reenvio do link ao tentar entrar ou ao pedir de novo |

## Roadmap da feature
1. API: contas e sessões. 2. Painel: telas e intermediário. 3. Remoção do Clerk e documentação.
