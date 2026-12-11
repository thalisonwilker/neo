---
name: product
description: PRD-lite da feature 0052 (autenticação própria no lugar do Clerk).
alwaysApply: false
---

# Product — Autenticação própria

> **Tier:** arquitetural · **Status:** aprovado · **Dono:** mantenedor do Neo

## Problema
O painel e a API dependem do Clerk para entrar, cadastrar e manter a sessão. Subir o Neo exige conta e quatro variáveis de um serviço externo, e a imagem do painel fica presa à instância usada no build. Identidades e e-mails ficam fora do controle local.

## Para quem
Quem usa o painel e quem hospeda o Neo.

## Resultado esperado / métrica de sucesso
- Métrica: variáveis do Clerk necessárias para subir o Neo. Baseline: 4 → Alvo: 0.

## Goals
- Cadastro, entrada, saída e recuperação de senha servidos pela própria API.
- Remover o Clerk do backend, do painel e da configuração.

## Non-goals
- Login social, link mágico, segundo fator, papéis e permissões, tela de administração.

## Riscos / premissas
- Há um servidor SMTP disponível para os e-mails.
- Os dados atuais são de teste e podem ser apagados (confirmado pelo mantenedor).
