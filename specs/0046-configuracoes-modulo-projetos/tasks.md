---
name: tasks
description: Decomposição e gates da feature 0046 — Configurações do módulo Projetos.
alwaysApply: false
---

# Tasks — 0046-configuracoes-modulo-projetos

> Decomposição da implementação. Cada task mapeia para um ou mais `AC-N` e possui um gate executável.

## Plano

| # | Task | Cobre AC | Depende de | Gate (comando) | Status |
|---|------|----------|------------|----------------|--------|
| 1 | Criar migration Alembic `0004` e modelo ORM `EspacoProjetosConfiguracaoORM` mapeando a tabela 1:1 `espaco_projetos_configuracoes` | AC-1, AC-9 | — | `uv run pytest tests/integration/test_projetos_config_repo.py -k "test_alembic_0004" -v` | done |
| 2 | Modelar entidade `ConfiguracaoDeProjetosDoEspaco`, enums, value objects e porta no domínio de Projetos com invariantes | AC-2, AC-3, AC-4, AC-6, AC-7, AC-8 | 1 | `uv run pytest tests/unit/domain/test_projetos_configuracao.py -v` | done |
| 3 | Implementar repositório SQLAlchemy `RepositorioDeConfiguracaoProjetosEspacoSQLAlchemy` com cálculo de horas alocadas e persistência | AC-4, AC-9 | 1, 2 | `uv run pytest tests/integration/test_projetos_config_repo.py -v` | done |
| 4 | Implementar casos de uso `ObterConfiguracaoProjetosEspaco` e `AtualizarConfiguracaoProjetosEspaco` com validação de ACL e permissões | AC-2, AC-4, AC-9 | 2, 3 | `uv run pytest tests/unit/application/test_configuracao_projetos.py -v` | done |
| 5 | Integrar validação de política `restritiva` de carga horária no caso de uso `CriarProjeto` (0044) | AC-5 | 4 | `uv run pytest tests/unit/application/test_criar_projeto.py -k "test_politica_restritiva" -v` | done |
| 6 | Implementar endpoints `GET` e `PUT /v1/espacos/{espaco_id}/projetos/configuracoes` em FastAPI com validação rigorosa de schemas | AC-1 a AC-9 | 4, 5 | `uv run pytest tests/e2e/test_api_projetos_config.py -v` | done |
| 7 | Habilitar item `Configurações` em `web/src/features/espacos/navegacao.ts` para Espaço Trabalho (`emBreve: false`) | AC-1 | — | `npm --prefix web run test -- src/features/espacos/navegacao.test.ts` | done |
| 8 | Adicionar métodos e tipagens de API em `web/src/lib/api/neo-client.ts` (`fetchConfiguracaoProjetosEspaco`, `atualizarConfiguracaoProjetosEspaco`) | AC-1 a AC-8 | 6 | `npm --prefix web run test -- src/lib/api/neo-client.test.ts` | done |
| 9 | Implementar componentes das 6 abas de configuração (`Geral`, `Recursos`, `Planejamento`, `Alertas`, `Visibilidade`, `Arquivamento`) com UI compacta e acessível | AC-2, AC-3, AC-4, AC-6, AC-7, AC-8, AC-10 | 8 | `npm --prefix web run test -- src/features/projetos/components/configuracao/` | done |
| 10 | Integrar defaults com 0044 (wizard consome padrões) e 0045 (listagem aplica visibilidade padrão) | AC-2, AC-7 | 9 | `npm --prefix web run test -- src/features/projetos/components/` | done |
| 11 | Implementar página `/dashboard/espacos/[id]/projetos/configuracoes/page.tsx` com tabs, isolamento neutro 404 e salvamento com feedback | AC-1, AC-9, AC-10 | 9, 10 | `npm --prefix web run test -- "src/app/dashboard/espacos/[id]/projetos/configuracoes/page.test.tsx"` | done |
| 12 | Executar bateria completa de Quality Gates (testes unitários, integração, E2E, concorrência, cobertura > 90%, linter, typecheck e auditoria da esteira) | AC-1 a AC-12 | 11 | `uv run pytest && npm --prefix web run test:coverage && npm --prefix web run build && uv run ruff check . && uv run mypy src && node scripts/audit-esteira.mjs` | done |

---

## Plano de teste detalhado (Condições Aprovadas)

1. **Espaços preexistentes e criação idempotente (Item 1):**
   - Teste de consulta em Espaço Trabalho sem registro prévio na tabela `espaco_projetos_configuracoes`: retorna e persiste automaticamente os valores padrão de fábrica.
   - Chamadas concorrentes ou repetidas criam exatamente 1 registro sem conflito de chave primária.
2. **Políticas de carga horária (Livre, Alerta, Restritiva) (Item 2 e 3):**
   - Teste de alocação de horas em cada uma das três políticas (`livre`, `alerta`, `restritiva`).
   - Teste de concorrência com 2 submissões quase simultâneas tentando alocar horas que excederiam a meta sob política restritiva (garantia de que exatamente 1 sucede e a outra recebe HTTP 422).
3. **Espaço já sobrecarregado (Item 4):**
   - Teste de ativação da política `restritiva` quando a soma das horas dos projetos contínuos já é `>= meta_espaco`. A configuração é salva com sucesso (200 OK) e os projetos preexistentes são mantidos intactos; novos cadastros com meta > 0 são bloqueados com 422.
4. **Preservação de Projetos existentes (Item 5):**
   - Teste verificando que a alteração dos valores padrão (tipo, ciclo, metodologia, prioridade e os 9 recursos) não modifica campos de projetos já persistidos no banco.
5. **Roteamento sem conflito estático vs dinâmico (Item 6):**
   - Teste de roteamento no Next.js App Router garantindo que `/dashboard/espacos/[id]/projetos/configuracoes` renderiza a view de configurações do módulo sem ser interceptada por `[projetoId]`.
6. **Sobrescrita de visibilidade padrão por filtros manuais (Item 7):**
   - Teste na listagem de projetos verificando que a configuração de visibilidade inicial é carregada no primeiro acesso e que a manipulação manual dos filtros de status na tela tem precedência imediata.
7. **Políticas persistidas sem simulação (Item 8):**
   - Teste verificando que alterações em Alertas e Arquivamento apenas gravam os campos no banco, sem disparar rotinas fictícias de notificação ou expurgo.
8. **Isolamento multi-tenant e segurança (Item 10):**
   - Teste garantindo que um usuário autenticado não consegue ler nem alterar configurações de Espaço pertencente a outro usuário (HTTP 404 neutro).
   - Teste garantindo HTTP 422 ao tentar configurar módulo de projetos em Espaço que não seja do tipo `trabalho`.
9. **Quality Gates estritos (Item 9):**
   - Pytest com cobertura > 90% no backend (`uv run pytest --cov=src/neo`).
   - Vitest com cobertura > 90% no frontend (`npm run test:coverage`).
   - Linters e checagem de tipos 100% verdes (`ruff`, `mypy`, `oxlint`, `tsc --noEmit`).
   - Build de produção sem erros (`npm run build`).
   - Validador da esteira aprovado (`node scripts/audit-esteira.mjs`).

---

## Divergências (SPEC_DEVIATION)
- [x] Nenhuma divergência identificada até o momento.

---

## Checklist de Definition of Done
- [x] Todos os critérios de aceite (AC-1 a AC-12) verificados por gates executáveis
- [x] Cobertura de código superior a 90% em backend e frontend
- [x] Qualidade estática 100% limpa (`ruff`, `mypy`, `oxlint`, `typecheck`)
- [x] Acessibilidade por teclado e leitores de tela validada
- [x] `docs/STATE.md` atualizado
