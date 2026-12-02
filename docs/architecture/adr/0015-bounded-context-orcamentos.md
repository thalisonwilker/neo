---
name: adr-0015
description: Bounded context Orçamentos — lançamentos em centavos inteiros por Espaço Trabalho com Projeto opcional, teto por Projeto e saldo calculado.
alwaysApply: false
---

# ADR-0015: Bounded context Orçamentos (lançamentos, saldo e teto por Projeto)

- **Status:** aceito
- **Data:** 2026-12-01
- **Decisores:** Thalyson Wilker (mantenedor do Neo)

## Contexto
O Espaço Trabalho precisa controlar o orçamento dos Projetos (receitas, despesas, saldo). Não haverá Espaço de finanças pessoais. A CLI `neo fin` é local e independente (SQLite) e não se relaciona com este módulo.

## Decisão
1. Novo contexto `Orcamentos` (`domain/`, `application/orcamentos/`) com agregado **Lançamento** (`tipo` receita|despesa, `valor_centavos` inteiro positivo, `data`, `descricao`, `espaco_id`, `projeto_id` opcional) e **Teto** por Projeto (tabela `orcamentos_projeto`, 1:1).
2. Dinheiro como **inteiro em centavos** (BRL fixo): sem ponto flutuante nem `Decimal` na fronteira. Saldo não é persistido: é `receitas − despesas`, calculado por agregação SQL.
3. Lançamento pertence ao **Espaço** (`espaco_id` NOT NULL, `ON DELETE CASCADE`) e a um Projeto opcional (`ON DELETE SET NULL`, para não perder histórico).
4. Acoplamento com Projetos só via ACL (`LeitorDeProjetosParaOrcamentos`); acoplamento com Identidade via `LeitorDeEspacoParaProjetos` já existente.
5. Disponível apenas no Espaço Trabalho nesta versão (422 nos demais).

## Consequências
- Migration `0008_orcamentos` cria `lancamentos` e `orcamentos_projeto`.
- Evolução mensal usa `extract(year/month)` (portável entre PostgreSQL e SQLite dos testes).
- Multi-moeda e categorias exigirão novo ADR.
