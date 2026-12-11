---
name: adr-0017
description: Autenticação própria na API, em substituição ao Clerk.
alwaysApply: false
---

# ADR-0017: Autenticação própria no lugar do Clerk

- **Status:** aceito
- **Data:** 2026-12-10
- **Decisores:** mantenedor do Neo

## Contexto
O ADR-0010 delegou identidade ao Clerk e previu reavaliar se a dependência virasse problema. O mantenedor decidiu removê-lo.

## Decisão
A API passa a controlar contas, com senha em Argon2id e Sessão opaca no banco, entregue em cookie HttpOnly. O painel intermedeia os pedidos à API. O cadastro é aberto, com confirmação de e-mail, e a recuperação de senha é por link.

Substitui a decisão de autenticação do ADR-0010 e a validação de token do Clerk descrita no ADR-0011. O restante dos dois continua valendo.

Descartadas: JWT próprio (revogação difícil) e Auth.js no painel (usuários em dois lugares).

## Consequências
- **+** Nenhum serviço externo de identidade; a imagem do painel não depende do ambiente.
- **−** O Neo passa a responder pela segurança de senhas e sessões.
- **−** Passa a exigir um servidor SMTP.
- **−** Perde Google, GitHub e link mágico.
