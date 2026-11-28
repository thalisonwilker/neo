---
name: domain
description: Modelo DDD da feature 0044 — novo bounded context Projetos, agregado Projeto com ConfiguracaoDeProjeto 1:1, invariantes de ciclo de vida e portas desacopladas.
alwaysApply: false
---

# Domain Model (DDD) — Cadastro de Projetos no Espaço Trabalho

> **Status:** aprovado (28/11/2026). Introduz o novo bounded context **Projetos**.
> Termos aqui definidos devem aparecer com grafia idêntica no código (`src/neo/domain/projetos/`, `src/neo/application/projetos/` e `web/src/features/projetos/`).

## Bounded Context
**Projetos** — Subdomínio **Core**. Primeiro módulo operacional de gestão dentro de um **Espaço**, separado do contexto **Identidade** (`Usuario` e `Espaco`) e independente de **Git Integration** / **Shortcut Integration** / futuro **Clientes**.

## Linguagem ubíqua
> Ao implementar a feature, promover os termos abaixo ao [glossário global](../../docs/glossary.md).

| Termo | Definição | NÃO confundir com |
|---|---|---|
| **Projeto** | Iniciativa estruturada pertencente a um único Espaço de Trabalho, com identificação, planejamento, status e configuração de recursos, independente de ferramentas externas | **Espaço** (`Identidade`) · **Repositório** (`Git`) · **Cliente** |
| **Ciclo de vida do Projeto** | Modelo temporal do Projeto: **Prazo definido** (`prazo_definido`) ou **Evolução contínua** (`evolucao_continua`), ortogonal a tipo, metodologia e status | **Status do Projeto** · **Metodologia** |
| **Status do Projeto** | Estado operacional do Projeto (`planejamento`, `em_andamento`, `pausado`, `concluido`, `cancelado`, `arquivado`), sempre iniciado em **Planejamento** (`planejamento`) | **Ciclo de vida do Projeto** |
| **Configuração de recursos do Projeto** | Conjunto lógico 1:1 com 9 preferências booleanas declarando intenção de uso de módulos no Projeto, sem provisionar entidades nem integrações | Módulos efetivamente implementados ou repositórios vinculados |
| **Data de encerramento** | Timestamp (`DateTime`) do encerramento efetivo do Projeto (`concluido`, `cancelado` ou `arquivado`), sempre nulo na criação | **Prazo final** (`Date`, previsão opcional) |
| **Repositório (conceitual futuro)** | Entidade externa de código-fonte vinculável futuramente a um ou mais Projetos no módulo `Entregas → Git` | Atributo direto da entidade **Projeto** |

## Agregados, entidades e value objects

- **Agregado `Projeto`** (raiz: `Projeto`)
  - **Entidade raiz `Projeto`:**
    - `id: UUID`
    - `espaco_id: UUID`
    - `criado_por_usuario_id: UUID`
    - `chave_idempotencia: ChaveIdempotencia | None`
    - `hash_idempotencia: str | None` (SHA-256 canônico do payload normalizado quando `chave_idempotencia` é informada)
    - `nome: NomeDoProjeto`
    - `descricao: DescricaoDoProjeto | None`
    - `objetivo: ObjetivoDoProjeto | None`
    - `tipo: TipoProjeto`
    - `ciclo_vida: CicloVidaProjeto`
    - `status: StatusProjeto` (sempre `StatusProjeto.PLANEJAMENTO` na criação)
    - `prioridade: PrioridadeProjeto`
    - `metodologia: MetodologiaProjeto`
    - `data_inicio: date | None`
    - `prazo_final: date | None`
    - `data_encerramento: datetime | None` (sempre `None` na criação)
    - `estimativa_horas: EstimativaHoras | None`
    - `meta_semanal_horas: MetaSemanalProjeto | None`
    - `configuracao: ConfiguracaoDeProjeto`
    - `criado_em: datetime`
    - `atualizado_em: datetime`
  - **Entidade filha 1:1 `ConfiguracaoDeProjeto`** (`projeto_id: UUID`, `criado_em: datetime`, `atualizado_em: datetime`):
    - `tarefas: bool = True`
    - `epicos: bool = True`
    - `roadmap: bool = True`
    - `controle_horas: bool = True`
    - `documentacao: bool = True`
    - `controle_financeiro: bool = False`
    - `git_deploys: bool = False`
    - `agentes_skills: bool = False`
    - `workflows_automacoes: bool = False`
  - **Value objects:**
    - `NomeDoProjeto`: string obrigatória de **1 a 100** caracteres após `strip()` (mesma convenção de `NomeDoEspaco`).
    - `DescricaoDoProjeto`: string opcional de até **2000** caracteres após `strip()`; texto vazio/apenas espaços normaliza para `None`.
    - `ObjetivoDoProjeto`: string opcional de até **1000** caracteres após `strip()`; texto vazio/apenas espaços normaliza para `None`.
    - `TipoProjeto` (`StrEnum`): `desenvolvimento_software`, `comercial`, `operacional`, `pesquisa`, `marketing`, `personalizado`.
    - `CicloVidaProjeto` (`StrEnum`): `prazo_definido`, `evolucao_continua`.
    - `StatusProjeto` (`StrEnum`): `planejamento`, `em_andamento`, `pausado`, `concluido`, `cancelado`, `arquivado`.
    - `PrioridadeProjeto` (`StrEnum`): `baixa`, `normal`, `alta`, `urgente` (padrão: `normal`).
    - `MetodologiaProjeto` (`StrEnum`): `kanban`, `scrum`, `lista_tarefas`, `personalizada` (padrão: `kanban`).
    - `EstimativaHoras`: `Decimal` com até 2 casas decimais e valor `>= 0`.
    - `MetaSemanalProjeto`: `Decimal` com até 2 casas decimais e `0 <= valor <= 168` (independente de `MetaSemanal` do Espaço).
    - `ChaveIdempotencia`: string opcional de 1 a 128 caracteres após `strip()` para proteção contra submissões duplicadas no mesmo Espaço.
  - **Invariantes** (regras sempre verdadeiras):
    1. Todo Projeto pertence exatamente a um **Espaço** existente do Usuário autenticado (com Primeiro acesso concluído) cujo tipo seja `trabalho`.
    2. Todo Projeto é criado com `status = StatusProjeto.PLANEJAMENTO` e `data_encerramento = None`.
    3. `prazo_final` nunca é obrigatório; quando `data_inicio` e `prazo_final` são informados, exige-se `prazo_final >= data_inicio`.
    4. Compatibilidade com ciclo de vida: em `prazo_definido`, `meta_semanal_horas` deve ser `None`; em `evolucao_continua`, `prazo_final` deve ser `None`.
    5. `estimativa_horas >= 0`; `0 <= meta_semanal_horas <= 168`.
    6. Nomes iguais de Projetos no mesmo Espaço ou em Espaços distintos do Usuário são permitidos (sem unicidade por nome).
    7. Todo Projeto nasce em transação única acompanhado de sua `ConfiguracaoDeProjeto` (valores padrão da Etapa 03 quando omitidos).
    8. `Projeto` não armazena URL, branch, credencial Git nem referência física obrigatória a `Cliente`.
    9. Ausência de `prazo_final` nunca caracteriza atraso; prazos futuros de Tarefas, Épicos, Marcos e Entregas permanecem independentes do `prazo_final` do Projeto.
  - **Fronteira de consistência:** `Projeto` + `ConfiguracaoDeProjeto` mudam juntos numa única transação atômica.

## Portas do domínio (`domain/projetos/ports.py`)
- **`RepositorioDeProjetos`:**
  - `criar_com_configuracao(projeto: Projeto) -> tuple[Projeto, bool]` (persiste Projeto + Configuração atomicamente; em corrida de `chave_idempotencia`, retorna `(existente, False)` se `hash_idempotencia` coincidir ou levanta `ChaveIdempotenciaConflitanteError` se divergir).
  - `buscar_por_id_no_espaco(espaco_id: UUID, projeto_id: UUID) -> Projeto | None` (garante pertencimento ao Espaço, após autorização do Espaço via `LeitorDeEspacoParaProjetos`).
  - `buscar_por_chave_idempotencia(espaco_id: UUID, chave: ChaveIdempotencia) -> Projeto | None`.
- **`LeitorDeEspacoParaProjetos`** (ACL para `Identidade`):
  - `obter_espaco_do_usuario(espaco_id: UUID, usuario_id: UUID) -> ResumoEspacoProprietario | None` (retorna apenas `id`, `usuario_id` e `tipo`, isolando ORM e detalhes do agregado `Usuario`).

## Eventos de domínio

| Evento (passado) | Disparado quando | Quem reage |
|---|---|---|
| `ProjetoCriado` | Usuário cria um Projeto e sua configuração em um Espaço Trabalho autorizado | Log estruturado na camada de aplicação (`usuario_id`, `espaco_id`, `projeto_id`, `tipo`, `ciclo_vida`), sem expor nome, descrição ou e-mail |

## Relações com outros contextos
- **Identidade → Projetos (Customer/Supplier + ACL):** `Projetos` consulta propriedade e tipo do Espaço por meio da porta `LeitorDeEspacoParaProjetos`, sem expor entidades de `Projetos` em `Identidade` nem violar isolamento multi-tenant.
- **Projetos → Painel Web (Open Host Service):** rotas REST `/v1/espacos/{espaco_id}/projetos*` na API FastAPI.
- **Projetos × Git Integration / futuro Clientes:** sem acoplamento físico nesta feature; o relacionamento conceitual futuro `Projeto 1:N VínculoProjetoRepositório N:1 Repositório` e `Cliente 1:N Projeto` permanece apenas previsto em design, sem tabelas antecipadas.
- **Nota:** atualizar [docs/architecture/context-map.md](../../docs/architecture/context-map.md) durante a execução da feature.
