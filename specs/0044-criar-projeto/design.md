---
name: design
description: Technical Design Doc da feature 0044 — persistência normalizada de projetos e configurações, API REST v1 transacional/idempotente e jornada web de 4 etapas no Espaço Trabalho.
alwaysApply: false
---

# Technical Design Doc — Cadastro de Projetos no Espaço Trabalho

> **Tier:** arquitetural · **Status:** aprovado (28/11/2026) · **Autor:** Antigravity · **Revisores:** Thalyson · **Data:** 2026-11-28
> Responde: **como** no nível de sistema.

## Links e artefatos

| Artefato | Onde | Link |
|---|---|---|
| Spec · Product · Domínio · Tasks | repositório | `./spec.md` · `./product.md` · `./domain.md` · `./tasks.md` |
| Contratos anteriores | repositório | [0040](../0040-criar-espaco/spec.md) · [0041](../0041-navegacao-contextual-espaco/spec.md) · [0042](../0042-navegacao-espaco-trabalho/spec.md) · [0043](../0043-organizacao-sidebar-contextual/spec.md) |
| ADRs de referência | repositório | [ADR-0010](../../docs/architecture/adr/0010-painel-web-nextjs-com-clerk.md) · [ADR-0011](../../docs/architecture/adr/0011-api-fastapi-com-postgresql.md) |

## Análise obrigatória do contexto e estado atual
A inspeção do codebase atual identificou os seguintes pontos estruturais que guiam este design:

1. **Banco e migrations ([models.py](../../src/neo/infrastructure/db/models.py), [0001](../../src/neo/infrastructure/db/migrations/versions/0001_identidade_inicial.py), [0002](../../src/neo/infrastructure/db/migrations/versions/0002_espaco_meta_e_agentes.py)):**
   - Existem 3 tabelas no schema atual (`emails_autorizados`, `usuarios`, `espacos`), com PK `Uuid(as_uuid=True)`, `DateTime(timezone=True)`, `SmallInteger`/`Boolean`/`String`, e `ForeignKey(..., ondelete="CASCADE")`.
   - A última migration é `0002_espaco_meta_e_agentes`. As migrations usam `batch_alter_table` quando alteram tabelas existentes para manter compatibilidade entre PostgreSQL (produção) e SQLite async (`aiosqlite` nos testes de integração).
2. **Camadas Python ([domain/identidade](../../src/neo/domain/identidade/entities.py), [application/identidade](../../src/neo/application/identidade/criar_espaco.py), [repositories.py](../../src/neo/infrastructure/db/repositories.py)):**
   - Domínio usa `@dataclass` e `StrEnum` puros sem dependências de framework/I/O.
   - Repositórios recebem `async_sessionmaker[AsyncSession]` e controlam atomicidade com `async with self._session_factory() as session, session.begin():`.
3. **API FastAPI ([app.py](../../src/neo/interfaces/api/app.py), [routes.py](../../src/neo/interfaces/api/routes.py), [error_handlers.py](../../src/neo/interfaces/api/error_handlers.py), [middleware.py](../../src/neo/interfaces/api/middleware.py)):**
   - Autenticação via `Depends(obter_identidade_autenticada)` usando JWT Clerk e allowlist em `ObterOuCriarUsuario`.
   - Erros seguem contrato JSON `{erro, mensagem, campo?}` via handlers globais (`401`, `403`, `409`, `422`, `503`). Ainda não existem handlers para `404` (`RecursoNaoEncontradoError`) nem `tipo_espaco_nao_suportado` (`422`).
   - `CORSMiddleware` hoje aceita `allow_headers=["Authorization", "Content-Type"]` — precisa incluir `"Idempotency-Key"` para submissão idempotente pelo browser.
4. **Painel Web (`web/`):**
   - `DashboardShell` ([shell-mode.ts](../../web/src/components/layout/shell-mode.ts)) habilita a sidebar para **qualquer** subrota `/dashboard/espacos/<id>/*` quando o Espaço `<id>` pertence ao usuário em `GET /v1/me`, e mantém a sidebar indisponível enquanto pendente ou para Espaços inexistentes/de terceiros.
   - `AppSidebar` ([app-sidebar.tsx](../../web/src/components/layout/app-sidebar.tsx)) segue a organização de 3 blocos após 0043 + remoção do contexto duplicado (`sidebar-header` usuário → `Navegação do Espaço` → `sidebar-footer` "Voltar ao Início"). Atualmente usa `defaultOpen={entrada.expandidoPorPadrao}`, que deixaria **Projetos** fechado ao acessar `/dashboard/espacos/<id>/projetos/novo` por URL direta/F5.
   - `<Toaster />` (`sonner`) já está montado globalmente em [layout.tsx](../../web/src/app/layout.tsx), além dos primitivos `Card`, `Button`, `LoadingButton`, `Input`, `Textarea`, `Select`, `RadioGroup`, `Switch`, `Badge`, `Separator`, `AlertDialog`, `Alert` e `Skeleton`.

## Goals / Non-goals
**Goals**
- Criar o bounded context `Projetos` respeitando `interfaces → application → domain ← infrastructure`.
- Persistir `projetos` e `projeto_configuracoes` atomicamente na migration reversível `0003_projetos_e_configuracoes`.
- Expor `POST /v1/espacos/{espaco_id}/projetos`, `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}` e `GET /v1/espacos/{espaco_id}/projetos/{projeto_id}/configuracao` com isolamento rigoroso (`404` uniforme) e suporte a `Idempotency-Key`.
- Entregar o wizard de 4 etapas e a visão geral pós-criação em `web/` com regras puras testáveis e atualização pontual do contrato `0042` (habilitando `Projetos → Criar novo Projeto`).

**Non-goals**
- Listagem (`Todos os Projetos`), edição, transição de status, módulos operacionais, integração Git e vínculo com Clientes.

## Design proposto

### 1. Persistência e Migration (`0003_projetos_e_configuracoes`)
Migration aditiva (`down_revision = "0002_espaco_meta_e_agentes"`), reversível com `drop_table` na ordem inversa (`projeto_configuracoes` → `projetos`), compatível com PostgreSQL e SQLite.

#### Tabela `projetos`
- `id`: `Uuid(as_uuid=True)` PK
- `espaco_id`: `Uuid(as_uuid=True)` NOT NULL FK `espacos.id` (`ON DELETE CASCADE`), índice `ix_projetos_espaco_id`
- `criado_por_usuario_id`: `Uuid(as_uuid=True)` NOT NULL FK `usuarios.id` (`ON DELETE CASCADE`), índice `ix_projetos_criado_por_usuario_id`
- `chave_idempotencia`: `String(128)` NULL; restrição `UniqueConstraint("espaco_id", "chave_idempotencia", name="uq_projetos_espaco_chave_idempotencia")` (PostgreSQL e SQLite permitem múltiplos `NULL`)
- `hash_idempotencia`: `String(64)` NULL (SHA-256 hexadecimal do payload normalizado quando `chave_idempotencia` é informada)
- `nome`: `String(100)` NOT NULL
- `descricao`: `Text` NULL
- `objetivo`: `Text` NULL
- `tipo`: `String(40)` NOT NULL + CHECK em `('desenvolvimento_software', 'comercial', 'operacional', 'pesquisa', 'marketing', 'personalizado')`
- `ciclo_vida`: `String(30)` NOT NULL + CHECK em `('prazo_definido', 'evolucao_continua')`
- `status`: `String(20)` NOT NULL + CHECK em `('planejamento', 'em_andamento', 'pausado', 'concluido', 'cancelado', 'arquivado')`
- `prioridade`: `String(20)` NOT NULL + CHECK em `('baixa', 'normal', 'alta', 'urgente')`
- `metodologia`: `String(30)` NOT NULL + CHECK em `('kanban', 'scrum', 'lista_tarefas', 'personalizada')`
- `data_inicio`: `Date` NULL
- `prazo_final`: `Date` NULL
- `data_encerramento`: `DateTime(timezone=True)` NULL
- `estimativa_horas`: `Numeric(10, 2)` NULL
- `meta_semanal_horas`: `Numeric(5, 2)` NULL
- `criado_em`: `DateTime(timezone=True)` NOT NULL
- `atualizado_em`: `DateTime(timezone=True)` NOT NULL
- Constraints adicionais de integridade:
  - `ck_projetos_prazo_apos_inicio`: `prazo_final IS NULL OR data_inicio IS NULL OR prazo_final >= data_inicio`
  - `ck_projetos_estimativa_nao_negativa`: `estimativa_horas IS NULL OR estimativa_horas >= 0`
  - `ck_projetos_meta_semanal_faixa`: `meta_semanal_horas IS NULL OR (meta_semanal_horas >= 0 AND meta_semanal_horas <= 168)`
  - `ck_projetos_ciclo_vida_campos`: `(ciclo_vida = 'prazo_definido' AND meta_semanal_horas IS NULL) OR (ciclo_vida = 'evolucao_continua' AND prazo_final IS NULL)`

#### Tabela `projeto_configuracoes`
- `projeto_id`: `Uuid(as_uuid=True)` PK + FK `projetos.id` (`ON DELETE CASCADE`)
- `tarefas`: `Boolean` NOT NULL `server_default=true()`
- `epicos`: `Boolean` NOT NULL `server_default=true()`
- `roadmap`: `Boolean` NOT NULL `server_default=true()`
- `controle_horas`: `Boolean` NOT NULL `server_default=true()`
- `documentacao`: `Boolean` NOT NULL `server_default=true()`
- `controle_financeiro`: `Boolean` NOT NULL `server_default=false()`
- `git_deploys`: `Boolean` NOT NULL `server_default=false()`
- `agentes_skills`: `Boolean` NOT NULL `server_default=false()`
- `workflows_automacoes`: `Boolean` NOT NULL `server_default=false()`
- `criado_em`: `DateTime(timezone=True)` NOT NULL
- `atualizado_em`: `DateTime(timezone=True)` NOT NULL

#### Evolução futura desacoplada (sem criação antecipada de tabelas)
- `Clientes` adicionará `cliente_id UUID NULL FK clientes.id ON DELETE SET NULL` em `projetos`.
- `Entregas → Git` criará `integracoes_git`, `repositorios` e `projeto_repositorios` (`N:M` com finalidade/configuração no vínculo) mantendo `projetos` livre de URLs, branches e tokens.

### 2. Aplicação e API FastAPI (`/v1`)
Novos casos de uso em `src/neo/application/projetos/`:
- `CriarProjeto`: autentica/resolve `Usuario` (`ObterOuCriarUsuario`) → verifica Primeiro acesso concluído (`409`) → consulta `LeitorDeEspacoParaProjetos` garantindo propriedade do Usuário (se ausente/terceiro → `EspacoNaoEncontradoError` `404 espaco_nao_encontrado`) → verifica `tipo == trabalho` (senão → `TipoEspacoNaoSuportadoError` `422`) → valida value objects/invariantes e monta `Projeto` (padrões: `desenvolvimento_software`, `evolucao_continua`, `normal`, `kanban`) + `hash_idempotencia` → se `chave_idempotencia` já existir no `espaco_id`: mesmo `hash` retorna `(existente, False)` (`200 OK`), `hash` diferente levanta `ChaveIdempotenciaConflitanteError` (`409`) → senão persiste `(projeto, True)` (`201 Created`) em transação única (`RepositorioDeProjetos.criar_com_configuracao`) → loga evento `ProjetoCriado`.
- `ObterProjeto`: resolve `Usuario` → valida `LeitorDeEspacoParaProjetos` (Espaço inexistente, de terceiro ou UUID inválido → `EspacoNaoEncontradoError` `404 espaco_nao_encontrado`) → parse seguro de `projeto_id` e consulta `RepositorioDeProjetos.buscar_por_id_no_espaco(espaco_id, projeto_id)` → se ausente/outro Espaço → `ProjetoNaoEncontradoError` (`404 projeto_nao_encontrado`).

Ajuste em `EspacoResponse` / `GET /v1/me`:
- Incluir `projetos_ativos: int = 0` calculado a partir da tabela `projetos` (`status IN ('planejamento', 'em_andamento', 'pausado')`), alimentando o dashboard do Espaço com dados reais (sem valores fictícios).

Rotas em `router_v1` (`tags=["Projetos"]`):
1. **`POST /v1/espacos/{espaco_id}/projetos`**
   - Cabeçalho opcional: `Idempotency-Key: str | None = Header(default=None)`
   - Corpo (`CriarProjetoRequest`, `extra="ignore"`):
     - `nome: str` (único obrigatório)
     - `descricao: str | None = None`
     - `objetivo: str | None = None`
     - `tipo: str = "desenvolvimento_software"`
     - `ciclo_vida: str | None = None` (se omitido: `"evolucao_continua"` para `desenvolvimento_software` ou `"prazo_definido"` para os demais tipos)
     - `prioridade: str = "normal"`
     - `metodologia: str = "kanban"`
     - `data_inicio: date | None = None`
     - `prazo_final: date | None = None`
     - `estimativa_horas: Decimal | None = None`
     - `meta_semanal_horas: Decimal | None = None`
     - `configuracao: ConfiguracaoProjetoRequest | None = None` (subcampos booleanos estritos com os 9 defaults da Etapa 03)
   - Respostas: `201 Created` (`ProjetoResponse` completo com `configuracao` e `espaco_id`), `200 OK` (mesmo `ProjetoResponse` em replay da mesma `Idempotency-Key` com mesmo payload no mesmo Espaço), `401`, `403`, `404` (`espaco_nao_encontrado`), `409` (`primeiro_acesso_pendente` ou `idempotencia_conflitante` quando a mesma `Idempotency-Key` é reutilizada com payload diferente), `422` (`dados_invalidos` com `campo` — inclusive campo incompatível com o ciclo de vida — ou `tipo_espaco_nao_suportado`).
2. **`GET /v1/espacos/{espaco_id}/projetos/{projeto_id}`**
   - `200 OK` → `ProjetoResponse` · `401`, `403`, `404` (`espaco_nao_encontrado` se o Espaço não existir/for de terceiro, ou `projeto_nao_encontrado` se o Espaço for válido e o Projeto não existir, for de outro Espaço ou UUID inválido).
3. **`GET /v1/espacos/{espaco_id}/projetos/{projeto_id}/configuracao`**
   - `200 OK` → `ConfiguracaoProjetoResponse` · `401`, `403`, `404` (`espaco_nao_encontrado` / `projeto_nao_encontrado`).

Ajustes em `app.py` e `error_handlers.py`:
- Injetar `repo_projetos: RepositorioDeProjetos | None = None` e `leitor_espaco_projetos: LeitorDeEspacoParaProjetos | None = None` em `create_app()`.
- Expandir `CORSMiddleware(allow_headers=["Authorization", "Content-Type", "Idempotency-Key"])`.
- Registrar handlers para `EspacoNaoEncontradoError` (`404`), `ProjetoNaoEncontradoError` (`404`), `TipoEspacoNaoSuportadoError` (`422`), `DadosProjetoInvalidosError` (`422`) e `ChaveIdempotenciaConflitanteError` (`409`).

### 3. Painel Web (`web/`)
- **Navegação (`web/src/features/espacos/navegacao.ts` + `app-sidebar.tsx`):**
  - Em `navegacaoTrabalho(espacoId)`, o item `criar-projeto` (`Projetos → Criar novo Projeto`) passa a ter `href: /dashboard/espacos/${espacoId}/projetos/novo` e `emBreve: false`.
  - Em `AppSidebar`, grupos expansíveis calculam `contemRotaAtiva = entrada.itens.some((i) => i.href === pathname && !i.emBreve)` e usam `defaultOpen={entrada.expandidoPorPadrao || contemRotaAtiva}` para abrir automaticamente **Projetos** quando a URL ativa for `/dashboard/espacos/<id>/projetos/novo`, sem perder a independência dos demais grupos (0042 AC-3) nem alterar a organização de 3 blocos (0043 + `b0dfa5b`).
- **Cliente API (`web/src/lib/api/neo-client.ts`):**
  - DTOs `ProjetoDTO`, `ConfiguracaoProjetoDTO`, `CriarProjetoPayload` e funções tipadas `criarProjeto(token, espacoId, payload, idempotencyKey)`, `fetchProjeto(token, espacoId, projetoId)` e `fetchConfiguracaoProjeto(token, espacoId, projetoId)` com mapeamento de `404`, `409`, `422`, `401`, `403`, `500`, `503`.
- **Regras puras (`web/src/features/projetos/projeto-rules.ts`):**
  - Catálogos de rótulos, descrições e preferências iniciais (6 tipos, 2 ciclos de vida com sugestão automática para `desenvolvimento_software`, 4 prioridades, 4 metodologias, 6 status, 9 recursos sendo 5 `true` e 4 `false` com marcação `"Funcionalidade futura"` nos módulos ainda não implementados).
  - Validação pura por etapa (Etapa 1: nome obrigatório trim 1–100, descrição <= 2000, objetivo <= 1000; Etapa 2: datas válidas, `prazo_final >= data_inicio`, `estimativa_horas >= 0`, `0 <= meta_semanal_horas <= 168`), preservando todos os dados ao alternar etapas ou ciclo de vida (e limpando apenas campo incompatível no payload enviado conforme escolha do ciclo).
  - Cálculo de `formularioAlterado` (dirty state) para acionar confirmação (`AlertDialog` no cancelar / `beforeunload`) quando houver alterações não salvas.
- **Rotas Next.js:**
  - `web/src/app/dashboard/espacos/[id]/projetos/novo/page.tsx` (`auth.protect()`) → `<CriarProjetoView espacoId={id} />`: verifica que o Espaço pertence ao Usuário e tem `tipo === 'trabalho'`; caso não seja `trabalho`, exibe aviso claro com link de volta ao dashboard do Espaço (sem montar formulário); exibe cabeçalho identificando o Espaço proprietário, stepper acessível das 4 etapas e formulário responsivo com `LoadingButton` + chave de idempotência estável por tentativa de criação (`crypto.randomUUID()` regenerada após sucesso ou cancelamento, mantida em retry de erro transitório se os dados não mudarem). Após `201`/`200`, exibe `toast.success(...)` e navega para `/dashboard/espacos/${id}/projetos/${projeto.id}`.
  - `web/src/app/dashboard/espacos/[id]/projetos/[projetoId]/page.tsx` (`auth.protect()`) → `<ProjetoVisaoGeralView espacoId={id} projetoId={projetoId} />`: carrega via `fetchProjeto` + `fetchConfiguracaoProjeto` (ou dados consistentes da API), trata `404` com estado neutro `"Projeto não encontrado"` sem vazar dados, renderiza cabeçalho (nome do Projeto, nome do Espaço, tipo, status `Planejamento`, prioridade, ciclo de vida), subnavegação (`Visão geral` ativa + `Tarefas`, `Épicos`, `Roadmap`, `Documentação`, `Configurações` marcadas `"Em breve"` com `aria-disabled="true"`), detalhes reais (`"Sem prazo definido"` sem indicador de atraso quando `prazo_final === null`) e os 9 recursos selecionados.

## Cobertura dos 5 eixos

### 1. Tech stack
Sem novas dependências externas de runtime em produção; usa FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, Next.js App Router, Clerk, React 19, Tabler Icons, Tailwind e componentes Base UI/shadcn já presentes. Em `devDependencies` do `web/`, inclui `@vitest/coverage-v8` para aferir cobertura > 90%.

### 2. Arquitetura base
Mantém rigorosamente a regra de dependências `interfaces → application → domain ← infrastructure`. Cria o bounded context `Projetos` isolado de `Identidade` (comunicação via ACL `LeitorDeEspacoParaProjetos`).

### 3. Infra
Adiciona a migration reversível `0003_projetos_e_configuracoes` com índices em `espaco_id` e `criado_por_usuario_id` e restrição única `(espaco_id, chave_idempotencia)`. Sem novos serviços, filas ou caches.

### 4. Qualidade
Testes por camada alinhados a [TESTING.md](../../docs/engineering/TESTING.md): unidade no domínio/value objects (Pytest) e regras puras (`projeto-rules.test.ts`), casos de uso em memória, integração PostgreSQL/SQLite incluindo rollback em falha na gravação da configuração, contratos FastAPI + isolamento multi-usuário/multi-espaço, e Vitest UI cobrindo cada `AC-1` a `AC-8`, com meta de cobertura > 90%.

### 5. Observabilidade
Log estruturado `ProjetoCriado` com `usuario_id`, `espaco_id`, `projeto_id`, `tipo` e `ciclo_vida` — sem nome, descrição, objetivo ou e-mail. Recusas `401`/`403` seguem contabilizadas pelo `ObservabilidadeMiddleware`.

## Mapa de dependências

| Dependência | Tipo | Descrição | Principais métodos / endpoints |
|---|---|---|---|
| Contexto `Identidade` | ACL interna | Verifica existência, propriedade e tipo do Espaço e Usuário com Primeiro acesso concluído | `ObterOuCriarUsuario`, `LeitorDeEspacoParaProjetos` |
| API FastAPI v1 | REST | Persistência e consulta de Projetos e Configurações | `POST /v1/espacos/{id}/projetos`, `GET .../projetos/{projetoId}`, `GET .../configuracao` |
| `NeoAccessGuard` & `DashboardShell` | UI React | Mantém sessão, lista de Espaços do Usuário e sidebar condicional | `useUsuarioNeo()`, `resolverModoDoShell()` |
| Primitivos UI (`web/src/components/ui`) | UI React | Componentes acessíveis do Design System + `sonner` | `Card`, `LoadingButton`, `AlertDialog`, `Switch`, `RadioGroup`, `Select`, `Badge` |

## Alternativas consideradas

| Alternativa | Prós | Contras | Por que (não) escolhida |
|---|---|---|---|
| Tabela dedicada `projeto_configuracoes` (1:1) **(escolhida)** | Normalização estrita, tipos booleanos tipados no SQL/ORM, extensibilidade limpa sem alterar `projetos`, integridade por FK `ON DELETE CASCADE` | Exige `JOIN`/`selectinload` na leitura do Projeto | Escolhida por manter separação clara entre identidade/planejamento do Projeto e preferências modulares |
| Coluna `JSONB` em `projetos` | Menos uma tabela na migration | Fraca garantia de schema no banco (especialmente compatibilidade SQLite dos testes) e menor clareza para consultas SQL futuras | Descartada para preservar tipagem forte e integridade relacional |
| Colunas booleanas dentro de `projetos` | Sem tabela adicional | Infla a tabela principal com flags operacionais que crescerão com novos módulos | Descartada para preservar manutenibilidade incremental |
| Enviar `Idempotency-Key` opcional no cabeçalho HTTP **(escolhida)** | Padrão REST consolidado, transparente ao corpo do domínio e não interfere em retries manuais posteriores após mudança de dados | Requer adicionar `"Idempotency-Key"` no `CORSMiddleware` | Escolhida para proteger contra duplo clique/reenvio de rede sem bloquear criação legítima de dois Projetos homônimos |

## Trade-offs e consequências
- Guardar apenas `ConfiguracaoDeProjeto` sem criar tabelas de módulos futuros evita acoplamento precoce, exigindo futuramente uma query simples caso os módulos consultem as flags ativas.
- A sugestão automática de `evolucao_continua` ao escolher `desenvolvimento_software` ocorre quando o Usuário ainda não escolheu manualmente um ciclo de vida na sessão do formulário (ou ao trocar o tipo antes de editar a Etapa 02), evitando sobrescrever uma decisão consciente do Usuário.

## Riscos

| Risco | Descrição | Prob. × Impacto | Ações / mitigações |
|---|---|---|---|
| Duplo submit / retry de rede | Clique duplo ou timeout gerar Projetos duplicados | médio × médio | Desabilitar botão durante envio + `LoadingButton` + `Idempotency-Key` única no banco por Espaço |
| Desalinhamento de contrato em `POST` vs `ciclo_vida` | Cliente enviar `prazo_final` com `evolucao_continua` | baixo × médio | Limpar campo incompatível ao montar payload no frontend e validar/rejeitar (`422`) na API/domínio |
| Regressão de cobertura no `web/` | Aferição de > 90% no painel | baixo × baixo | `@vitest/coverage-v8` configurado em `web/` medindo cobertura dos módulos novos/alterados |

## ADR
- Propor criação do **`ADR-0012` (`docs/architecture/adr/0012-bounded-context-projetos-e-configuracao-modular.md`)** após aprovação do design, formalizando: (1) novo bounded context `Projetos` separado de `Identidade`; (2) tabela 1:1 `projeto_configuracoes`; (3) independência estrita de Git e Clientes; (4) estratégia de `Idempotency-Key`.

## Decisões confirmadas (ex-questões em aberto)
- [x] **Limites de texto:** `nome` até 100 caracteres, `descricao` até 2000 e `objetivo` até 1000.
- [x] **Campos incompatíveis com ciclo de vida na API:** rejeitados com `422 dados_invalidos` (`campo: "prazo_final"` ou `"meta_semanal_horas"`); o wizard limpa o campo incompatível no payload antes do envio.
- [x] **Valores padrão:** `tipo = "desenvolvimento_software"`, `ciclo_vida = "evolucao_continua"`, `prioridade = "normal"`, `metodologia = "kanban"`, `status = "planejamento"`.
- [x] **Idempotência (`Idempotency-Key`):** `200 OK` para mesma chave + mesmo payload; `409 Conflict` (`idempotencia_conflitante`) para mesma chave + payload diferente; frontend gera nova chave sempre que os dados da submissão mudarem.
- [x] **Contador `Projetos ativos` no dashboard do Espaço:** alimentado por contagem real (`EspacoResponse.projetos_ativos`) sem valores fictícios. Listagem completa de Projetos mantida como próxima feature.
- [x] **Diferenciação `Espaço não encontrado` vs `Projeto não encontrado`:** preservados os contratos da 0041 (sidebar indisponível para Espaço inválido/de terceiro; sidebar disponível para Espaço válido com Projeto inexistente/de outro Espaço).
- [x] **Cobertura > 90% no `web/`:** autorizado `@vitest/coverage-v8`.
