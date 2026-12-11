---
name: spec
description: Contrato da feature 0052 — cadastro, entrada, saída e recuperação de senha próprios, sem Clerk.
alwaysApply: true
---

# Spec — 0052-autenticacao-propria

> **Fonte da verdade.** Status: aprovado · Tier: arquitetural

## Resumo
O Neo passa a controlar contas e sessões na própria API, e o Clerk é removido.

## Critérios de aceite

### AC-1: Cadastro
- **Dado** um e-mail sem conta **Quando** envio e-mail válido e senha de 10 a 128 caracteres
- **Então** a conta é criada sem confirmação e recebo por e-mail um link válido por 24 horas; senha fora do limite ou e-mail inválido → 422 no campo.

### AC-2: E-mail já cadastrado não é revelado
- **Dado** um e-mail com conta **Quando** alguém tenta cadastrá-lo
- **Então** a resposta é igual à de um cadastro novo, a conta não muda e o dono recebe um aviso por e-mail.

### AC-3: Confirmar o e-mail
- **Quando** uso o link de confirmação e informo a senha da conta **Então** a conta é confirmada; link usado ou expirado → erro, com opção de pedir outro.
- Senha errada → 422 no campo `senha`, a conta continua sem confirmação e o link continua valendo. Vale o limite do AC-5.
- Quem não criou a conta não sabe a senha: o caminho para ficar com o e-mail é "Esqueci a senha" (AC-9). Isso impede que um terceiro cadastre o e-mail de outra pessoa e mantenha a senha.

### AC-4: Entrar
- **Dado** uma conta confirmada **Quando** envio e-mail e senha corretos **Então** recebo o cookie de Sessão e vou ao destino pós-login.
- Senha errada e e-mail inexistente → 401 com a mesma mensagem. Conta não confirmada com senha certa → 403 e novo link.

### AC-5: Limite de tentativas
- **Dado** 5 falhas em 15 minutos para um e-mail **Quando** há nova tentativa **Então** 429, mesmo com a senha certa, até a janela passar.

### AC-6: Rotas protegidas
- Sem cookie, com Sessão expirada (30 dias) ou revogada → 401 na API e, no painel, volta para `/auth/sign-in`.
- Um Usuário não acessa dados de outro.

### AC-7: Sair
- **Quando** saio **Então** a Sessão é revogada no servidor e o cookie é apagado; o token antigo passa a dar 401.

### AC-8: Pedir nova senha
- **Quando** informo um e-mail em "Esqueci a senha" **Então** a resposta é igual exista ou não a conta; se existir, recebe um link válido por 1 hora. Máximo de 3 envios por hora por e-mail.

### AC-9: Redefinir a senha
- **Quando** uso um link válido com senha nova **Então** a senha muda, o e-mail fica confirmado, as Sessões são revogadas e os links anteriores deixam de valer; link usado ou expirado → erro.

### AC-10: Segredos protegidos
- Senha só em Argon2id; tokens só como hash; nenhum dos dois aparece em log; e-mail aparece mascarado.

### AC-11: Origem dos pedidos
- Pedido de escrita com `Origin` diferente de `NEO_PAINEL_URL` → 403.

### AC-12: Telas do painel
- Entrar, cadastrar, confirmar, esqueci a senha e redefinir, em pt-BR, com carregamento e erro. "Minha conta" mostra o e-mail e troca a senha, o que exige a senha atual e revoga as outras Sessões.

### AC-13: Clerk removido
- Nenhuma dependência, variável ou import do Clerk no código, nas imagens e no Compose; o Primeiro acesso e as Boas-vindas continuam funcionando.

### AC-14: Painel como intermediário
- O navegador só fala com o painel; o endereço da API é configurado em tempo de execução, e a mesma imagem serve a qualquer ambiente.

### AC-15: Migração
- A migration `0009` apaga os dados de Usuário atuais, cria a estrutura nova e funciona em PostgreSQL 17 e SQLite.

## Casos de borda e erros
- E-mail com maiúsculas ou espaços é normalizado.
- SMTP fora do ar: o cadastro é gravado, a falha é registrada e o link pode ser pedido de novo.
- Dois cadastros simultâneos do mesmo e-mail criam uma só conta.

## Fora de escopo
Login com Google ou GitHub, link mágico, segundo fator, papéis, bloqueio de usuários, troca de e-mail, exclusão de conta, integração da CLI com a conta.

## Contratos substituídos
0036 (entrada e cadastro pelo Clerk) e, na 0037, AC-2 a AC-5, AC-10 e AC-14, com a Lista de permissão e o comando `neo api permitir`. As respostas 403 "fora da lista" das specs 0044 e 0046 deixam de existir. Da 0036 AC-1/AC-2, `/api` deixa de ser protegida pelo proxy (a API responde 401); da 0039 AC-1, `app/api` volta a existir apenas para o repasse `/api/neo`.

## Rastreabilidade
- [product.md](product.md) · [design.md](design.md) · [domain.md](domain.md)
- [ADR-0017](../../docs/architecture/adr/0017-autenticacao-propria.md)
