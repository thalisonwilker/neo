---
name: domain
description: Modelo de domínio da feature 0052 (Usuário, Sessão, Token de conta).
alwaysApply: false
---

# Domain Model — Autenticação própria

## Bounded Context
**Identidade** (supporting). Passa a incluir credenciais e sessões. O contexto "Painel Web (Acesso)" deixa de depender de terceiros.

## Linguagem ubíqua
| Termo | Definição | NÃO confundir com |
|---|---|---|
| **Usuário** | Pessoa com conta no Neo, identificada por e-mail único | Account financeira |
| **Sessão** | Entrada válida de um Usuário, revogável | Sessão de terminal |
| **Token de conta** | Segredo de uso único enviado por e-mail, para confirmar o e-mail ou redefinir a senha | Token de Sessão |

A **Lista de permissão** é aposentada.

## Agregados
- **Usuário** (raiz): `Email`, `SenhaHash`, confirmação de e-mail, Espaços. E-mail único; só entra com e-mail confirmado, e a confirmação exige o link e a senha.
- **Sessão**: pertence a um Usuário; expira ou é revogada.
- **Token de conta**: finalidade, validade e uso único.

## Eventos de domínio
| Evento | Quem reage |
|---|---|
| `ContaCadastrada` | envia a confirmação |
| `SenhaRedefinida` | revoga as Sessões |

> `docs/glossary.md` e `docs/architecture/context-map.md` são atualizados junto com o código.
