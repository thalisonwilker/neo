---
name: glossary
description: Linguagem ubíqua do projeto Neo.
alwaysApply: false
---

# Glossário — Linguagem Ubíqua

> Vocabulário oficial do sistema Neo. O mesmo termo aparece aqui, nas especificações (`specs/`), no código e na interface de linha de comando.

| Termo | Definição | NÃO confundir com | Contexto (bounded context) |
|---|---|---|---|
| **API Token / Personal Access Token** | Credencial de autenticação gerada no provedor Git (Personal Access Token no GitHub; API Token combinado com e-mail no Bitbucket Cloud, onde *App Passwords* foram descontinuadas) | Senha de login da conta web ou chave SSH | `Configuration & Secrets` |
| **Analysis / Análise** | Processo de inspecionar uma demanda e correlacioná-la com branches, commits e critérios de aceite | Telemetria ou profiling de performance | `Analysis & Correlation` |
| **Agent Code / Agente de Codificação** | Ferramenta ou agente de IA executável no terminal responsável por auxiliar na escrita e refatoração de código (ex.: Antigravity CLI via comando `agy`) | Script de automação simples ou chamada direta de API de LLM | `Agent & SDD Orchestration` |
| **Antigravity CLI (agy)** | Interface oficial de linha de comando do Google Antigravity para interação com agentes no terminal | Gemini CLI ou SDKs de modelos puros | `Agent & SDD Orchestration` |
| **Branch** | Linha independente de desenvolvimento em um repositório Git (`main`, `feature/*`, `bugfix/*`), identificada pelo nome e hash do último commit | Tag estática ou fork de repositório | `Git Integration` |
| **Commit** | Registro imutável de alteração no histórico de um repositório Git, identificado por um hash SHA | Task ou story de gerenciamento de projeto | `Git Integration` |
| **Keyring** | Cofre de credenciais nativo do sistema operacional (Keychain no macOS, Secret Service no Linux, Credential Manager no Windows) acessado via biblioteca `keyring` | Arquivo `.env` em texto puro ou `config.toml` | `Configuration & Secrets` |
| **Module / Módulo** | Domínio de primeiro nível da CLI (ex.: `neo git`, `neo tasks`) | Pacote externo instalado via `pip` | `CLI & Commands` |
| **Model / Modelo** | Identificador do modelo de linguagem/raciocínio repassado ao agente de codificação (ex.: `Gemini 3.8 Flash`) | Provedor de Git ou serviço de tarefas | `Agent & SDD Orchestration` |
| **Provider / Provedor** | Plataforma de hospedagem Git suportada pela interface comum do Neo (`github` para GitHub e `bitbucket` para Bitbucket Cloud) | Serviço de gestão de tarefas (`shortcut`) | `Git Integration` |
| **Provedor de tarefas** | Serviço de gestão de trabalho acessado pelo contrato `TaskProvider`; atualmente, Shortcut | Provedor Git ou item de checklist | `Shortcut Integration` |
| **Capacidade opcional** | Operação que um provedor pode oferecer além do contrato comum, como iterações ou workflows | Funcionalidade garantida em todos os provedores | `Shortcut Integration` |
| **Pull Request (PR)** | Proposta de merge entre duas branches submetida a revisão no provedor Git | Commit isolado ou merge local | `Git Integration` |
| **SDD Provider / Provedor SDD** | Ferramenta ou esteira de desenvolvimento orientado a especificações (ex.: `spec-driven` e `spec-kit`) | Provedor de repositórios Git | `Agent & SDD Orchestration` |
| **Repository (Repo)** | Repositório de código hospedado no provedor Git, identificado por um `slug` dentro de um `workspace` | Diretório qualquer no sistema de arquivos sem Git | `Git Integration` |
| **Repositório local** | Diretório que contém um repositório Git conhecido pelo Neo | Workspace remoto | `Git Integration` |
| **Repositório selecionado** | Repositório local usado como contexto persistente dos comandos Git do Neo | Diretório corrente do terminal | `Git Integration` |
| **Task** | ID de tarefa associado a um repositório local no contexto Git | Branch ou commit | `Git Integration` |
| **Story / Card** | Unidade de trabalho, feature, bug ou chore gerenciada no Shortcut | Issue de repositório Git | `Shortcut Integration` |
| **Workspace** | Conceito unificado no Neo para o escopo proprietário dos repositórios: equivale a um **Workspace** no Bitbucket Cloud e a uma **Organization** ou **conta pessoal de usuário** no GitHub | Pasta local de trabalho no computador | `Git Integration` |
| **Account / Conta** | Conta bancária ou carteira detentora de saldo (`checking`, `savings`, `investment`, `credit`, `cash`) | Provedor de Git ou usuário do sistema | `Personal Finance` |
| **Category / Categoria** | Classificação de despesa ou receita financeira (ex.: `alimentacao`, `moradia`, `salario`) | Tag de commit ou rótulo de branch | `Personal Finance` |
| **Transaction / Transação** | Movimentação financeira pontual registrada (despesa ou receita) com data, valor e conta | Transação de banco de dados ACID ou commit Git | `Personal Finance` |
| **Balance / Balanço** | Saldo líquido apurado por conta e patrimônio consolidado | Limite de crédito ou orçamento futuro | `Personal Finance` |
| **Monthly Summary / Resumo Mensal** | Apuração consolidada de entradas, saídas e resultado líquido de um mês com detalhamento por categoria | Extrato bancário de conta individual | `Personal Finance` |
| **Painel** | Aplicação web do Neo em `web/` | A CLI `neo` | `Painel Web (Acesso)` |
| **Sessão do painel** | Estado autenticado do usuário no painel, mantido pelo Clerk | Sessão de terminal ou credencial da CLI no Keyring | `Painel Web (Acesso)` |
| **Rota protegida** | Rota do painel que só responde com sessão válida | Rota pública de entrada ou cadastro | `Painel Web (Acesso)` |
| **Método de entrada** | Forma de provar identidade no painel: Google, e-mail e senha ou link mágico | Provedor Git do Neo (`github` e `bitbucket`) | `Painel Web (Acesso)` |
| **Usuário** | Pessoa registrada no Neo, ligada a uma única identidade do Clerk | Conta do Clerk sem registro no Neo · Account financeira | `Identidade` |
| **Lista de permissão** | E-mails autorizados a virar Usuário, editada por `neo api permitir` | Lista de permissão do Clerk (complementar, configurada à mão) | `Identidade` |
| **Primeiro acesso** | Etapa única em que o Usuário informa o nome de exibição e cria o primeiro Espaço | Primeiro login no Clerk | `Identidade` |
| **Espaço** | Agrupador da vida do Usuário no painel, de tipo `trabalho`, `estudos`, `hobbies` ou `pessoal`, com nome (até 100 caracteres), Meta semanal e a preferência de Agentes sugeridos | **Workspace** do provedor Git | `Identidade` |
| **Meta semanal** | Horas por semana (inteiro de 1 a 168) que o Usuário quer dedicar a um Espaço | Horas lançadas | `Identidade` |
| **Meta sugerida** | Meta semanal proposta pelo tipo do Espaço: trabalho 30 h, estudos 10 h, hobbies 8 h, pessoal 8 h | Meta semanal escolhida | `Identidade` |
| **Agentes sugeridos** | Preferência do Espaço: quer que o Neo crie os agentes e skills sugeridos para o tipo (por ora só guardada) | Agente de Codificação (CLI) | `Identidade` |
| **Boas-vindas** | Tela mostrada uma vez, ao concluir o Primeiro acesso | Tela inicial do painel | `Identidade` |
| **Destino pós-login** | Caminho interno para onde o usuário vai depois de entrar no painel | URL externa informada em parâmetro | `Painel Web (Acesso)` |
| **Projeto** | Iniciativa estruturada pertencente a um único Espaço de Trabalho, independente de provedores Git e Clientes | **Espaço** (`Identidade`) · **Repositório** (`Git`) · **Cliente** | `Projetos` |
| **Ciclo de vida do Projeto** | Modelo temporal do Projeto (`prazo_definido` ou `evolucao_continua`), ortogonal a tipo, metodologia e status | **Status do Projeto** · **Metodologia** | `Projetos` |
| **Status do Projeto** | Estado operacional do Projeto (`planejamento`, `em_andamento`, `pausado`, `concluido`, `cancelado`, `arquivado`), sempre iniciado em `planejamento` | **Ciclo de vida do Projeto** | `Projetos` |
| **Configuração de recursos do Projeto** | Conjunto 1:1 de 9 preferências booleanas de módulos (`tarefas`, `epicos`, `roadmap`, `controle_horas`, `documentacao`, `controle_financeiro`, `git_deploys`, `agentes_skills`, `workflows_automacoes`) | Entidades ou integrações provisionadas | `Projetos` |
| **Data de encerramento** | Timestamp efetivo de encerramento do Projeto (`DateTime`), nunca previsão; sempre nula na criação | **Prazo final** (`Date`, previsão opcional) | `Projetos` |
| **Tarefa** | Unidade de trabalho operacional de um Espaço, com status, prioridade, prazos e ciclo de conclusão; em Trabalho e Pessoal pertence a um Projeto, em Estudos e Hobbies é avulsa (ADR-0014) | **Task** da CLI Git · **Story** do Shortcut | `Tarefas` |
| **Status da Tarefa** | Estado do ciclo de vida da tarefa (`pendente`, `em_andamento`, `bloqueada`, `concluida`, `cancelada`) | **Status do Projeto** | `Tarefas` |
| **Prioridade da Tarefa** | Nível de criticidade/urgência da tarefa (`baixa`, `normal`, `alta`, `urgente`), por padrão `normal` | **Prioridade do Projeto** | `Tarefas` |
| **Transferência de Tarefa** | Operação explícita que transfere a titularidade de uma Tarefa entre Projetos elegíveis distintos do mesmo Espaço | Duplicação de tarefa | `Tarefas` |
| **Quadro Kanban** | Modo de visualização de tarefas organizado em 5 colunas por status (`pendente`, `em_andamento`, `bloqueada`, `concluida`, `cancelada`) com movimentação direta | Visão em lista compacta | `Tarefas` |
| **Indicadores de Tarefas** | Apuração consolidada de total, distribuição por status, atraso civil (`America/Sao_Paulo`) e percentual de conclusão | Horas apontadas (timesheet) | `Tarefas` |
| **Épico** | Iniciativa estratégica de médio/longo prazo vinculada a um Projeto que agrupa e acompanha o progresso de múltiplas tarefas | Tarefa individual | `Épicos` |
| **Status do Épico** | Estado do ciclo de vida do épico (`planejamento`, `em_andamento`, `concluido`, `cancelado`) | Status de Tarefa | `Épicos` |
| **Progresso do Épico** | Métrica percentual calculada com base na razão de tarefas concluídas sobre o total de tarefas vinculadas | Estimativa em horas | `Épicos` |
| **Reunião** | Encontro ou alinhamento síncrono registrado no Espaço Trabalho (opcionalmente associado a um Projeto), contendo horário, pauta e link de videochamada | Evento de calendário externo com sincronização OAuth | `Reuniões` |
| **Status da Reunião** | Estado da reunião (`agendada`, `realizada`, `cancelada`) com atalhos de transição rápida | Status de Tarefa | `Reuniões` |
| **Central de Prazos** | Visão agregada e consolidada de tarefas com prazos de todos os projetos do Espaço, agrupadas por urgência (Atrasadas, Vencem Hoje, Esta Semana, Próximos 30 dias) | Gráfico de Gantt complexo | `Prazos` |
| **Agendamento** | Bloco opcional de uma Tarefa (dia, hora de início e de fim) em que ela será feita; no máximo um por Tarefa | **Prazo final** · **Reunião** | `Tarefas` |
| **Tarefa aberta** | Tarefa `pendente`, `em_andamento` ou `bloqueada` | Tarefa não concluída (inclui canceladas) | `Tarefas` |
| **Agenda** | Leitura dos Itens de agenda de um período, em todos os Espaços do Usuário | **Central de Prazos** | `Agenda` |
| **Item de agenda** | Entrada do calendário: um Agendamento, um Prazo final ou uma Reunião | **Tarefa** (pode gerar dois itens) | `Agenda` |
