---
name: spec
description: Contrato da feature 0045 — Todos os Projetos no Espaço Trabalho.
alwaysApply: true
---

# Spec — 0045-listar-projetos

> **Fonte da verdade.** Status: aprovado
> Critérios de aceite (Given/When/Then) executáveis para a listagem consolidada de Projetos no Espaço Trabalho.

## Resumo
Disponibilizar a página de consulta consolidada "Todos os Projetos" no Espaço Trabalho (`/dashboard/espacos/<id>/projetos`), com busca textual, filtros por status e tipo, ordenação determinística com desempate por `id`, paginação padronizada, layout vertical compacto e limpo sem poluição visual, diferenciação precisa dos contadores (total geral, filtrados e ativos), indicadores operacionais/financeiros honestos (sem valores fictícios), 3 botões de ação rápida acessíveis por teclado e leitores de tela, e rota ativada na sidebar contextual.

---

## Critérios de aceite

### AC-1: Habilitação e navegação na sidebar contextual do Espaço Trabalho
- **Dado** um usuário autenticado navegando em um Espaço do tipo `trabalho`
- **Quando** a sidebar contextual for exibida
- **Então** o item `Projetos → Todos os Projetos` deve estar habilitado (não mais identificado como "Em breve"), apontando para `/dashboard/espacos/<id>/projetos` com ícone semântico de workspace
- **E** ao navegar para essa rota, o grupo `Projetos` deve se expandir automaticamente e o item `Todos os Projetos` deve receber `aria-current="page"`
- **E** o item `Configurações` do grupo `Projetos` deve continuar identificado como "Em breve" (`aria-disabled="true"`).

### AC-2: Consulta paginada com isolamento e contratos de segurança da 0044
- **Dado** o endpoint `GET /v1/espacos/{espaco_id}/projetos`
- **Quando** uma requisição for realizada
- **Então** a API deve aplicar rigorosamente os contratos de segurança estabelecidos na Feature 0044:
  - Se a requisição não tiver credencial/sessão válida → retornar HTTP 401 Unauthorized
  - Se o usuário não tiver acesso autorizado à aplicação → retornar HTTP 403 Forbidden
  - Se o usuário tiver primeiro acesso pendente (`usuario.primeiro_acesso_pendente == True`) → retornar HTTP 409 Conflict
  - Se o `espaco_id` não existir ou pertencer a outro usuário → retornar HTTP 404 Not Found neutro
  - Se o Espaço existir e pertencer ao usuário mas seu tipo não for `trabalho` → retornar HTTP 422 Unprocessable Entity
  - Se a requisição for válida e autorizada → retornar HTTP 200 com envelope paginado contendo:
    - `itens`: lista dos projetos da página
    - `total_geral`: contagem total de projetos do Espaço
    - `total_filtrado`: contagem de projetos correspondentes aos filtros ativos
    - `total_ativos`: contagem de projetos do Espaço com status em (`planejamento`, `em_andamento`, `pausado`)
    - `pagina`: número da página atual
    - `tamanho_pagina`: tamanho da página
    - `total_paginas`: total de páginas calculado para o conjunto filtrado.

### AC-3: Busca textual, filtros combinados e ordenação determinística no backend
- **Dado** um Espaço com projetos cadastrados
- **Quando** a consulta `GET /v1/espacos/{espaco_id}/projetos` for enviada com parâmetros
- **Então** a busca textual (`busca`) deve filtrar no nome do projeto de forma insensível a maiúsculas/minúsculas (case-insensitive) e com remoção de espaços em branco nas extremidades
- **E** os filtros de `status` e `tipo` devem restringir os resultados aos valores exatos informados quando presentes
- **E** a ordenação (`ordenar_por`) deve suportar `atualizado_em` (padrão), `criado_em` e `nome`, respeitando a direção `ordem` (`desc` por padrão ou `asc`)
- **E** em todos os cenários de ordenação, o campo `id` deve ser utilizado obrigatoriamente como critério de desempate final determinístico (ex.: `ORDER BY projetos.atualizado_em DESC, projetos.id DESC`)
- **E** a consulta deve ser executada em SQL parametrizado único sem problemas de consulta N+1.

### AC-4: Padronização da paginação e comportamento de filtros
- **Dado** o mecanismo de paginação da API e da interface
- **Quando** os parâmetros de paginação forem avaliados:
  - Página inicial padrão: `1` (mínimo `1`)
  - Tamanho de página padrão: `20` (mínimo `1`, máximo `100`)
  - Qualquer valor fora desses limites (ex.: `pagina=0`, `tamanho_pagina=-1`, `tamanho_pagina=101`) deve ser rejeitado imediatamente pelo backend com HTTP 422 Unprocessable Entity
- **E** na interface web, ao alterar qualquer filtro de status, tipo ou termo de busca textual, a paginação deve retornar automaticamente para a página 1
- **E** a navegação entre páginas deve desabilitar os botões "Anterior" (na primeira página) e "Próxima" (na última página).

### AC-5: Layout vertical compacto e integridade dos indicadores
- **Dado** a exibição de cada projeto na listagem vertical
- **Quando** o card compacto for renderizado
- **Então** deve manter um visual limpo e sóbrio, evitando excesso de badges e poluição visual:
  - Exibir nome com destaque legível, descrição concisa (ou omitida se vazia), badge de Status e badge de Tipo
  - Ciclo de vida e metodologia apresentados de forma discreta em texto secundário
  - Informações temporais: Data de início (ou "—"), Prazo final formatado (ou "Sem prazo definido" sem qualquer falso indicativo de atraso para ciclo contínuo ou prazo ausente), e última atualização
- **E** nos indicadores operacionais:
  - Horas estimadas: exibir valor real formatado (ex.: "120h") ou "—" se não informado
  - Meta semanal: exibir valor real formatado (ex.: "20h/sem") para evolução contínua ou "—" se não configurado
  - Tarefas totais, concluídas, pendentes, progresso e horas trabalhadas: exibir "—" com tooltip explicativo acessível, nunca valores fictícios nem zero simulado
- **E** nos indicadores financeiros:
  - Orçamento previsto, valor utilizado e saldo disponível: exibir "—" com tooltip explicativo acessível, nunca valores monetários fictícios.

### AC-6: Ações rápidas com acessibilidade plena (teclado e leitores de tela)
- **Dado** um card de projeto na listagem
- **Quando** o usuário navegar até a seção de ações rápidas
- **Então** deve disponibilizar 3 botões com ícones semânticos:
  1. `Visão geral`: link interativo com foco navegável levando a `/dashboard/espacos/<espaco_id>/projetos/<projeto_id>`
  2. `Tarefas`: botão indisponível marcado com `aria-disabled="true"`, preservando a capacidade de foco por teclado (`tabindex="0"`) e tooltip acessível via `aria-describedby` / `aria-label` explicando "Módulo de tarefas em breve"
  3. `Configurações`: botão indisponível marcado com `aria-disabled="true"`, preservando foco por teclado (`tabindex="0"`) e tooltip acessível via `aria-describedby` / `aria-label` explicando "Configurações do projeto em breve"
- **E** acionar os botões desabilitados por clique ou tecla (Enter/Espaço) não deve disparar navegação, submissão nem erros no console.

### AC-7: Cabeçalho com diferenciação de contadores e estados da página
- **Dado** a página `/dashboard/espacos/<id>/projetos`
- **Quando** carregada com sucesso
- **Então** o cabeçalho deve exibir de forma clara e diferenciada os 3 contadores:
  - **Total geral de Projetos:** total cadastrado no Espaço
  - **Total de Projetos filtrados:** quantidade resultante da busca e dos filtros ativos
  - **Total de Projetos ativos:** quantidade de projetos com status `planejamento`, `em_andamento` ou `pausado`
- **E** disponibilizar o botão "Novo Projeto" apontando para `/dashboard/espacos/<id>/projetos/novo`
- **E** tratar todos os estados da página:
  - *Carregamento:* skeleton alinhado ao layout da lista
  - *Sem projetos no Espaço:* estado vazio com ação de criar o primeiro projeto
  - *Sem resultados para os filtros:* estado informativo com botão de limpar filtros e busca
  - *Falha de comunicação/API:* mensagem amigável com botão de tentar novamente
  - *Espaço inexistente/não autorizado:* barreira neutra de "Espaço não encontrado".

### AC-8: Qualidade, arquitetura e garantias técnicas (Quality Gates)
- **Dado** a implementação completa da feature 0045
- **Quando** executados os testes e verificações estáticas
- **Então** o backend deve cobrir com testes unitários e de integração:
  - Casos de busca, filtros combinados, ordenação determinística e desempate por ID
  - Validação de paginação (limites 1..100, HTTP 422 em valores inválidos)
  - Isolamento multi-tenant (garantia de que projetos de outro usuário ou outro espaço jamais são retornados)
  - Prevenção de consultas N+1 via carregamento único (eager join com `projeto_configuracoes` quando aplicável) e uso exclusivo de SQL parametrizado
- **E** o frontend deve cobrir com testes de componentes e integração:
  - Comportamento de navegação na sidebar e destaque ativo
  - Respeito aos estados vazios, skeletons e exibição dos 3 contadores
  - Reset da página para 1 ao modificar filtros
  - Navegação e acessibilidade por teclado para tooltips e botões desabilitados
- **E** a cobertura de código deve ser superior a 90% no backend e no frontend
- **E** todos os Quality Gates do projeto (`ruff check`, `mypy`, `vitest`, `typecheck`, `oxlint`, `oxfmt`) devem passar com zero erros.

---

## Matriz de decisão

| Parâmetro `busca` | Parâmetro `status` | Parâmetro `tipo` | Projetos no Espaço | Contadores esperados (`geral`, `filtrado`, `ativos`) | Resultado exibido | AC |
|---|---|---|---|---|---|---|
| ausente | ausente | ausente | 0 projetos | `geral=0`, `filtrado=0`, `ativos=0` | Empty state "Criar primeiro projeto" | AC-2, AC-7 |
| ausente | ausente | ausente | 3 (2 em andamento, 1 concluído) | `geral=3`, `filtrado=3`, `ativos=2` | Lista com 3 cards, ordenados por `atualizado_em DESC, id DESC` | AC-2, AC-3, AC-5 |
| "Portal" | ausente | ausente | 3 (1 chamado "Portal", em andamento) | `geral=3`, `filtrado=1`, `ativos=2` | Lista com 1 card correspondente à busca | AC-3, AC-7 |
| ausente | `em_andamento` | ausente | 3 (2 em andamento, 1 concluído) | `geral=3`, `filtrado=2`, `ativos=2` | Lista com os 2 projetos em andamento | AC-3, AC-7 |
| ausente | `concluido` | ausente | 3 (2 em andamento, 1 concluído) | `geral=3`, `filtrado=1`, `ativos=2` | Lista com 1 projeto concluído | AC-3, AC-7 |
| "Inexistente" | ausente | ausente | 3 projetos | `geral=3`, `filtrado=0`, `ativos=2` | Empty state "Nenhum resultado encontrado" + Limpar filtros | AC-6, AC-7 |
| ausente | ausente | `comercial` | 3 projetos (nenhum comercial) | `geral=3`, `filtrado=0`, `ativos=2` | Empty state "Nenhum resultado encontrado" + Limpar filtros | AC-6, AC-7 |
| ausente | ausente | ausente | `pagina=0` ou `tamanho_pagina=101` | N/A | HTTP 422 Unprocessable Entity | AC-4 |
| — | — | — | Espaço de terceiro ou inexistente | N/A | HTTP 404 Not Found neutro | AC-2 |
| — | — | — | Espaço do tipo `pessoal` | N/A | HTTP 422 Unprocessable Entity | AC-2 |

---

## Casos de borda e erros
- **Parâmetros de paginação inválidos:** `pagina < 1` ou `tamanho_pagina < 1` ou `tamanho_pagina > 100` retornam HTTP 422 com detalhes claros do erro de validação.
- **Busca vazia ou somente com espaços:** termos contendo apenas espaços em branco devem ser normalizados como ausência de filtro de busca, sem quebrar a consulta.
- **Caracteres especiais na busca:** caracteres como `%`, `_`, aspas ou barras devem ser devidamente sanitizados/escapados no SQLAlchemy prevenindo injection ou falhas de wildcard indesejadas.
- **Projetos com campos opcionais nulos:** `descricao`, `objetivo`, `data_inicio`, `prazo_final`, `meta_semanal_horas` e `estimativa_horas` devem ser renderizados elegantemente sem erros de `undefined` ou `null`.
- **Projetos contínuos sem prazo:** não exibir tags de "atrasado" ou alerta temporal quando `prazo_final` for nulo.
- **Acessibilidade de tooltips:** elementos com `aria-disabled="true"` recebem `tabindex="0"`, `role="button"` ou tag semântica apropriada com `aria-describedby` apontando para o conteúdo do tooltip, garantindo leitura por leitores de tela e foco via teclado (Tab).
- **Alteração concorrente de filtros:** cancelamento de requisições pendentes via `AbortController` ao digitar ou alternar filtros rapidamente.

---

## Fora de escopo
- Edição e exclusão de Projetos (CRUD posterior).
- Criação e persistência de Tarefas.
- Criação e persistência de Orçamentos e Transações de Projetos.
- Controle e apontamento de horas trabalhadas.
- Telas de configurações individuais de cada Projeto.
- Telas de configurações globais de Projetos.
- Integrações de repositórios Git e pipelines de deploy.
- Habilitação da página nos demais tipos de Espaço (`estudos`, `hobbies`, `pessoal`).

---

## Rastreabilidade
- Feature anterior: `specs/0044-criar-projeto/spec.md` (bounded context `Projetos`, ADR-0012).
- Contratos de segurança: Feature 0044 (401, 403, 404, 409, 422).
- Navegação: `specs/0042-navegacao-espaco-trabalho/spec.md` e `specs/0043-organizacao-sidebar-contextual/spec.md`.
- Regras de domínio e portas: `src/neo/domain/projetos/`.
