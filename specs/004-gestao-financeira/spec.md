# Spec 004 — Gestão financeira por projeto

## Objetivo
Controle gerencial (não contábil/fiscal) de receitas, despesas, aportes, retiradas, transferências, estornos, orçamentos e contas, por projeto. Opcional: `Project.finance_enabled` (padrão desligado). Desligar preserva os dados e responde 404 às rotas.

## Regras financeiras (fonte única: `apps/finance/services.py`)
- Valores: `Decimal` (2 casas), nunca float. Moeda por movimentação; indicadores sempre por moeda (a do projeto por padrão); nunca somar moedas diferentes.
- Tipos: receita (+operacional), despesa (−operacional), aporte (+, não operacional), retirada (−, não operacional), transferência (entre contas; fora de resultado e do saldo do projeto), estorno (exige movimentação original: estorno de despesa = entrada que reduz despesas; estorno de receita = saída que reduz receitas).
- Status armazenados: previsto, pendente, parcial, liquidado, cancelado. Atrasado = calculado (vencimento < hoje, não liquidado, não cancelado, restante > 0). Rótulos: receita liquidada = "Recebido", despesa liquidada = "Pago".
- Liquidação (`FinancialSettlement`) é registro individual; parcial permitido; nunca duplica a movimentação; é revertida (não apagada) para correção.
- Receitas/despesas realizadas = liquidações operacionais (regime de caixa; data = data da liquidação). Resultado = receitas − despesas operacionais. Saldo = saldo inicial + entradas efetivas − saídas efetivas (inclui aportes/retiradas). Saldo projetado = saldo + entradas pendentes − saídas pendentes do período. Orçamento disponível = orçamento − despesas realizadas; projetado = − realizadas − pendentes comprometidas.
- Canceladas não contam. Transferências não são resultado.
- Épicos: custo atribuído ao épico efetivo = épico da tarefa vinculada (se houver) senão o épico da movimentação — nunca contado duas vezes.
- Orçamentos sobrepostos: cada orçamento mede seu escopo; os totais do projeto vêm das movimentações (nunca somando orçamentos). Bloqueio de gastos só com `block_on_exceed` explícito.
- Edição: movimentação com liquidação não muda tipo/moeda/projeto e o valor previsto não fica abaixo do liquidado; toda alteração de valor/data/categoria/status vai para o histórico (`FinancialChange`). Liquidadas não são excluídas (cancelar só sem liquidações; senão estornar).

## Escopo
Categorias por projeto (iniciais por tipo), contas (várias por usuário, autorizadas por projeto), movimentações, liquidações, anexos (privados, servidos por view com checagem de dono), orçamentos (alertas 50/75/90/100 configuráveis), recorrências e parcelamentos idempotentes, fluxo de caixa (dia/semana/mês/ano), dashboard, contas a pagar/receber, aba Financeiro no épico, widget na Home (oculta por preferência), calendário, notificações, relatórios (tela/CSV/XLSX/PDF), importação CSV (mapeamento, prévia, duplicidades, relatório de erros), backup/restauração JSON por projeto.

## Fora de escopo
Integração bancária/OFX (arquitetura preparada: parser plugável), conversão de moeda (moedas ficam separadas), competência como regime alternativo no fluxo (dado `competence_date` existe e é usado nos relatórios de competência).
