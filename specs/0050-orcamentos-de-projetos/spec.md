---
name: spec
description: Contrato da feature 0050 — Orçamentos de Projetos no Espaço Trabalho (receitas, despesas, saldo, teto por projeto).
alwaysApply: true
---

# Spec — 0050-orcamentos-de-projetos

> **Fonte da verdade.** Status: aprovado (tier arquitetural; decisão no [ADR-0015](../../docs/architecture/adr/0015-bounded-context-orcamentos.md))

## Resumo
Habilita o grupo **Orçamentos** do Espaço Trabalho: lançamentos de **receitas** e **despesas** por Projeto (ou sem Projeto), **saldo** por Projeto e consolidado, e **teto planejado** por Projeto. Só BRL, valores em centavos inteiros. Fora de escopo: Espaço de finanças pessoais, categorias, multi-moeda, anexos, Orçamentos fora do tipo Trabalho.

## Critérios de aceite
- **AC-1 (navegação):** No Espaço Trabalho, Orçamentos → Dashboard, Receitas, Despesas e Saldo são navegáveis (`/orcamentos`, `/orcamentos/receitas`, `/orcamentos/despesas`, `/orcamentos/saldo`); Configurações segue "Em breve".
- **AC-2 (criar):** Dado um Espaço Trabalho, quando envio `POST /v1/espacos/{id}/lancamentos` com `tipo` (`receita`|`despesa`), `valor_centavos` (1 a 99.999.999.999), `data` e `descricao` (1–200), opcionalmente `projeto_id`, então 201 com o lançamento; `projeto_id` de outro Espaço → 404; valor ≤ 0, descrição vazia ou tipo inválido → 422.
- **AC-3 (listar):** `GET /v1/espacos/{id}/lancamentos` lista por data decrescente com filtros `tipo`, `projeto_id`, `mes` (`AAAA-MM`), `busca`, paginação 1-indexada (padrão 20, máx. 100) e totais do filtro (`total_receitas_centavos`, `total_despesas_centavos`).
- **AC-4 (editar/excluir):** `PUT` substitui os campos editáveis e `DELETE` remove (204); lançamento inexistente ou de outro Espaço → 404.
- **AC-5 (resumo):** `GET /v1/espacos/{id}/orcamento/resumo?mes=AAAA-MM` (padrão: mês atual em `America/Sao_Paulo`) retorna totais do mês e acumulados (receitas, despesas, saldo = receitas − despesas), uma linha por Projeto do Espaço (mais "Sem projeto" se houver lançamentos) com teto e percentual consumido, e evolução dos 6 meses terminando em `mes`.
- **AC-6 (teto):** `PUT /v1/espacos/{id}/projetos/{projeto_id}/orcamento` define `valor_planejado_centavos` (>0) ou `null` para remover; percentual consumido = despesas acumuladas ÷ teto.
- **AC-7 (segurança):** Espaço de outro usuário → 404; Espaço que não é Trabalho → 422 `tipo_espaco_nao_suportado`; sem token → 401.
- **AC-8 (painel):** As páginas Dashboard, Receitas, Despesas e Saldo exibem valores em R$ (pt-BR), permitem criar/editar/excluir lançamentos (Receitas e Despesas) e definir o teto (Saldo), com estados de carregamento, vazio e erro.
