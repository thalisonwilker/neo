# Padrões de página

Sempre inicie por um padrão (`templates/patterns/*`) e preencha os blocos.

| Padrão | Estrutura |
|---|---|
| dashboard | page_header → indicadores (`neo-grid`/`neo-metric`) → widgets/gráficos → atividades |
| list | page_header (CTA à direita) → indicadores → barra de filtros/busca → tabela/lista → paginação → estado vazio |
| detail | breadcrumbs → page_header (status + ações) → indicadores → abas → conteúdo + lateral → histórico |
| form | page_header → `form_card` (campos agrupados, ajuda, erros, Salvar/Cancelar) |
| settings | layout administração → navegação secundária → seções |
| report | filtros/período → indicadores → gráficos → tabelas → exportação |
| kanban | page_header → filtros → colunas com contador → cards |

Uma única ação primária por cabeçalho, no lado direito. Sem títulos duplicados.
