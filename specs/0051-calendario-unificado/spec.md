---
name: spec
description: Contrato da feature 0051 — calendário unificado no Início (tarefas e reuniões de todos os Espaços), agendamento de tarefas em bloco de horário e criação rápida.
alwaysApply: true
---

# Spec — 0051-calendario-unificado

> **Fonte da verdade.** Status: **aprovado** (02/12/2026) · Tier: arquitetural
> [design](./design.md) (aprovado) · [domain](./domain.md) · [tasks](./tasks.md) · [ADR-0016](../../docs/architecture/adr/0016-agendamento-e-leitura-de-agenda.md).

## Resumo
O Início passa a ser o lugar onde o Usuário vê e planeja o que tem para fazer: um calendário com visões de
mês, semana e dia que reúne Tarefas e Reuniões de **todos os seus Espaços**, contadores e próximas tarefas
com dados reais, e criação rápida de Tarefa. A Tarefa ganha um **Agendamento** opcional (o bloco de tempo em
que será feita), separado do Prazo final.

É a primeira de duas entregas. A segunda é a sincronização bidirecional com o Google Agenda.

## Termos
| Termo | Significado |
|---|---|
| **Agendamento** | Bloco opcional de uma Tarefa: dia, hora de início e hora de fim em que o Usuário pretende fazê-la |
| **Prazo final** | Data limite da Tarefa (já existe; continua sendo só data) |
| **Item de agenda** | O que aparece no calendário: um Agendamento, um Prazo final ou uma Reunião |
| **Tarefa aberta** | Tarefa `pendente`, `em_andamento` ou `bloqueada` |

Todas as datas e horas são apuradas em `America/Sao_Paulo`, qualquer que seja o fuso do navegador.
A semana vai de domingo a sábado.

## Critérios de aceite

### Agendamento

- **AC-1:** Dado uma Tarefa de qualquer Espaço, quando a crio ou edito informando dia, hora de início e hora
  de fim, então o Agendamento é salvo e exibido na Tarefa; quando o removo, a Tarefa continua existindo com
  os demais dados.
- **AC-2:** Dado um Agendamento incompleto (falta dia, início ou fim) ou com fim menor ou igual ao início,
  quando tento salvar, então recebo 422 e nada é alterado. O Agendamento começa e termina no mesmo dia.
- **AC-3:** Dado uma Tarefa com Prazo final, quando agendo um dia posterior ao prazo, então o Agendamento é
  salvo e a interface avisa que está depois do prazo.
- **AC-4:** Dado Tarefas criadas antes desta entrega, quando a migração é aplicada, então ficam sem
  Agendamento e sem outra alteração; o downgrade da migração funciona. Cada Tarefa tem no máximo um Agendamento.

### Calendário do Início

- **AC-5:** Dado um Usuário com Tarefas e Reuniões em Espaços diferentes, quando abre `/dashboard/overview`,
  então o calendário mostra os Itens de agenda de todos os seus Espaços, cada um com o nome e a cor do
  Espaço, e nenhum item de outro Usuário.
- **AC-6:** O que aparece segue a matriz de decisão abaixo.
- **AC-7:** Dado o calendário, quando alterno entre **Mês**, **Semana** e **Dia**, então a data de referência
  é mantida; "‹", "›" e "Hoje" navegam pela unidade da visão ativa. A visão inicial é Mês.
- **AC-8:** Na visão Mês, cada dia mostra até 3 itens e "+N" para os demais; acionar "+N" ou o número do dia
  abre a visão Dia daquela data.
- **AC-9:** Nas visões Semana e Dia, itens com hora (Agendamentos e Reuniões) ocupam a faixa correspondente
  ao início e à duração; Prazos finais ficam numa faixa "dia inteiro"; itens sobrepostos aparecem lado a
  lado, todos legíveis e acionáveis.
- **AC-10:** Dado um item no calendário, quando o aciono, então posso ver e editar a Tarefa ou a Reunião sem
  sair do Início, e o calendário, os contadores e as próximas tarefas refletem a mudança ao salvar.

### Contadores, próximas tarefas e painéis

- **AC-11:** Os contadores "Hoje", "Esta semana", "Este mês" e "Este ano" mostram a quantidade de Tarefas
  abertas distintas com Prazo final ou Agendamento no período. Uma Tarefa com as duas datas no mesmo período
  conta uma vez. Reuniões não contam, nem atrasadas
  de períodos anteriores.
- **AC-12:** "Próximas tarefas" lista até 10 Tarefas abertas de todos os Espaços: primeiro as atrasadas (da
  mais antiga para a mais nova), depois pela data mais próxima, de hoje em diante, entre Agendamento e Prazo
  final. Cada linha mostra título, Espaço, data e a marca de atraso quando couber.
- **AC-13:** No cartão "Espaços", a legenda mostra "<Tipo> · N tarefas abertas" (singular quando 1) e
  "<Tipo> · sem tarefas ainda" quando o Espaço não tem Tarefa alguma.
- **AC-14:** No painel de um Espaço, "Em andamento e para hoje" lista as Tarefas abertas `em_andamento` ou
  com Agendamento ou Prazo final hoje, e "Agenda" lista os próximos 5 itens com data de hoje em diante.
- **AC-15:** Dado que a consulta falha, quando o Início ou o painel carregam, então mostram erro com opção de
  tentar de novo, nunca zero ou "nenhuma tarefa". Enquanto carregam, mostram estado de carregamento.

### Criação rápida

- **AC-16:** Dado o Início, quando aciono "Nova tarefa", então informo Espaço, título e, opcionalmente, Prazo
  final e Agendamento, e a Tarefa criada aparece no calendário sem recarregar a página.
- **AC-17:** Na visão Mês, criar a partir de um dia pré-preenche o Prazo final; nas visões Semana e Dia,
  criar a partir de um horário vago pré-preenche um Agendamento de 1 hora.
- **AC-18:** Em Espaço Trabalho ou Pessoal o Projeto é **obrigatório** e só Projetos elegíveis são listados;
  em Estudos e Hobbies o campo não aparece. Sem Projeto elegível, a criação é bloqueada com orientação e link
  para criar um Projeto.

### Correção da Central de Prazos

- **AC-19:** Dado um Espaço com mais de 100 Tarefas com prazo, quando abro Prazos, então nenhuma Tarefa aberta
  de nenhum dos grupos é omitida.
- **AC-20:** "Atrasadas", "Vencem hoje", "Esta semana" e "Próximos 30 dias" contêm só Tarefas abertas, e "Esta semana"
  termina no sábado.

### Segurança e qualidade

- **AC-21:** A leitura da agenda sem autenticação retorna 401; ela só devolve dados de Espaços do próprio
  Usuário.
- **AC-22:** O calendário é utilizável por teclado, cada item tem nome acessível com título, horário e Espaço,
  o estado não depende só de cor, e não há rolagem horizontal da página em 375 px.
- **AC-23:** O período consultado é devolvido por completo, sem corte silencioso por limite de página.

## Matriz de decisão (o que aparece no calendário)

| Origem | Estado | Data | Aparece? | Como |
|---|---|---|---|---|
| Tarefa | aberta | Agendamento | Sim | bloco no horário |
| Tarefa | aberta | Prazo final | Sim | item de dia inteiro, marcado como prazo |
| Tarefa | aberta, atrasada | Prazo final | Sim | no dia do prazo, marcado como atrasado |
| Tarefa | aberta | Agendamento e Prazo final | Sim | os dois itens, mesmo no mesmo dia |
| Tarefa | `concluida` | qualquer | Sim | esmaecido e riscado |
| Tarefa | `cancelada` | qualquer | Não | |
| Tarefa | qualquer | só Data de início ou nenhuma | Não | |
| Reunião | `agendada` ou `realizada` | início e fim | Sim | bloco no horário |
| Reunião | `cancelada` | qualquer | Não | |

## Casos de borda
- Reunião que atravessa a meia-noite ou dura vários dias aparece em cada dia que ocupa.
- Reunião com fim igual ao início aparece no horário com altura mínima legível.
- Excluir ou transferir uma Tarefa: a exclusão remove os itens; a transferência preserva o Agendamento.
- Repetir a criação com a mesma `Idempotency-Key` não duplica; o Agendamento faz parte do conteúdo comparado.
- Concluir uma Tarefa não apaga o Agendamento.
- Usuário sem Espaços ou sem itens: calendário vazio, contadores em `0` e mensagem de orientação.

## Relação com specs anteriores
Ao implementar, atualizar conscientemente:
- **0038:** substitui AC-2, AC-3, AC-5 (legenda) e AC-6 (dados vazios) e retira do "fora de escopo" as visões
  Semana e Dia. A visão "Ano" continua fora.
- **0047:** acrescenta o Agendamento à Tarefa.
- **0048:** muda o AC-2 (grupos de Prazos só com Tarefas abertas).
- A regra de Projeto obrigatório (0047, 0049, ADR-0013 e ADR-0014) **não muda**.

## Fora de escopo
> Vinculante.
- Sincronização com Google Agenda ou outro calendário externo (próxima spec).
- Recorrência de Tarefas ou Reuniões.
- Mais de um Agendamento por Tarefa; Agendamento que atravessa dias.
- Compromisso avulso (evento que não é Tarefa nem Reunião).
- Arrastar e redimensionar itens no calendário.
- Notificações e lembretes.
- Visão "Ano" e filtros no calendário.
- Criação rápida de Reunião; Reuniões fora do Espaço Trabalho.
- Horas apontadas: "Horas na semana", "Horas por dia", "Hábitos" e "Sugestões do NEO" seguem como estão.
- CLI (`neo tasks` continua ligada ao Shortcut).

## Decisões da revisão (02/12/2026)
Confirmadas pelo Usuário: Projeto continua obrigatório; Agendamento em bloco, um por Tarefa e no mesmo dia;
visões Mês, Semana e Dia; concluídas esmaecidas e canceladas ocultas; contadores sem atrasadas de períodos
anteriores; semana de domingo a sábado, inclusive em Prazos; correção de Prazos nesta entrega.
