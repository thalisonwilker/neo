---
name: domain
description: Modelo de domínio e linguagem ubíqua da feature 0046.
alwaysApply: false
---

# Domain Model — 0046-configuracoes-modulo-projetos

> **Bounded Context:** Projetos · **Fronteira externa:** Identidade (Espaço) via ACL

## Linguagem Ubíqua (Glossário da Funcionalidade)

| Termo | Significado |
|---|---|
| **Configuração de Projetos do Espaço** (`ConfiguracaoDeProjetosDoEspaco`) | Entidade de configuração agregada que define os parâmetros e políticas de gestão de projetos de um Espaço do tipo Trabalho específico (relação 1:1 com Espaço). |
| **Política de Carga Horária** (`PoliticaCargaHoraria`) | Regra de governança aplicada à alocação de horas semanais dos projetos contínuos: `livre` (permite ultrapassar a meta do Espaço), `alerta` (notifica visualmente sobrecarga sem bloquear) ou `restritiva` (bloqueia o cadastro de novos projetos contínuos que excedam a meta semanal do Espaço). |
| **Alocação de Horas Semanais** (`BalancoCargaHorariaEspaco`) | Cálculo consolidado que cruza a meta semanal do Espaço com a soma das metas de horas semanais dos projetos contínuos ativos (`planejamento`, `em_andamento`, `pausado`). |
| **Padrões de Novos Projetos** (`PadroesNovosProjetos`) | Conjunto de preferências que pré-preenchem as etapas de identificação e planejamento no wizard de cadastro de projeto. |
| **Recursos Modulares Padrão** (`RecursosModularesPadrao`) | Lista de booleanos que determina quais dos 9 módulos operacionais vêm habilitados por padrão para novos projetos. |
| **Política de Alertas de Prazo** (`PoliticaAlertasPrazo`) | Parâmetros de antecedência em dias e regras de sinalização de vencimento para projetos com prazo definido. |
| **Política de Visibilidade** (`PoliticaVisibilidadeListagem`) | Conjunto de status de projeto que compõem o filtro inicial padrão ao abrir a página Todos os Projetos. |
| **Política de Arquivamento** (`PoliticaArquivamento`) | Parâmetros de tempo (dias) para arquivamento de projetos concluídos, cancelados ou inativos. |
| **Inatividade de Projeto** | Tempo em dias sem qualquer atualização cadastral ou movimentação registrada na entidade Projeto (`atualizado_em`). |

---

## Entidades e Objetos de Valor

```
ConfiguracaoDeProjetosDoEspaco (Aggregate Root / Entity)
├── id: UUID (PK, mapeia 1:1 espaco_id)
├── espaco_id: UUID
├── padroes: PadroesNovosProjetos (Value Object)
│   ├── tipo_padrao: TipoProjeto
│   ├── ciclo_vida_padrao: CicloVidaProjeto
│   ├── metodologia_padrao: MetodologiaProjeto
│   └── prioridade_padrao: PrioridadeProjeto
├── recursos_padrao: RecursosModularesPadrao (Value Object)
│   ├── tarefas: bool
│   ├── epicos: bool
│   ├── roadmap: bool
│   ├── controle_horas: bool
│   ├── documentacao: bool
│   ├── controle_financeiro: bool
│   ├── git_deploys: bool
│   ├── agentes_skills: bool
│   └── workflows_automacoes: bool
├── planejamento_horas: PoliticaPlanejamentoHoras (Value Object)
│   └── politica: PoliticaCargaHoraria (livre | alerta | restritiva)
├── alertas_prazo: PoliticaAlertasPrazo (Value Object)
│   ├── ativo: bool
│   ├── dias_antecedencia: int (1..365)
│   ├── alerta_prazo_proximo: bool
│   └── alerta_prazo_vencido: bool
├── visibilidade: PoliticaVisibilidadeListagem (Value Object)
│   └── status_visiveis_padrao: tuple[StatusProjeto, ...]
├── arquivamento: PoliticaArquivamento (Value Object)
│   ├── ativo: bool
│   ├── dias_apos_conclusao: int | None
│   ├── dias_apos_cancelamento: int | None
│   └── dias_inatividade: int | None
├── criado_em: datetime
└── atualizado_em: datetime
```

---

## Invariantes de Negócio

1. **Relação 1:1 Estrita com Espaço Trabalho:**
   Cada Espaço do tipo Trabalho possui exatamente uma `ConfiguracaoDeProjetosDoEspaco`. Espaços de outros tipos (`estudos`, `hobbies`, `pessoal`) rejeitam a criação/consulta com código de domínio `TipoEspacoNaoSuportado`.
2. **Imutabilidade Retroativa de Projetos:**
   Alterar as preferências e recursos padrão na configuração **nunca** altera os projetos já criados.
3. **Validação de Carga Horária Restritiva:**
   Quando a política for `restritiva`, a criação de um novo projeto contínuo com `meta_semanal_horas` que faça `(soma_atual + nova_meta) > meta_espaco` deve ser rejeitada pela camada de aplicação com erro de domínio `SobrecargaDeCargaHorariaRestritiva`.
4. **Dias de Alerta e Arquivamento Válidos:**
   Dias de antecedência de alerta devem estar entre `1` e `365`. Dias de arquivamento (se ativos) devem ser inteiros estritamente positivos (`>= 1`).
5. **Visibilidade Não Vazia:**
   A lista de status visíveis por padrão não pode ser vazia (ao menos um status deve estar selecionado).
