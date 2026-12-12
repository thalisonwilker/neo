# Plano — Spec 006

Django + Templates + HTMX; sem migrações nem dependências novas.

## Decisões
- **Um único ponto de resolução**: `apps/workprojects/context.py` (`current_project`, `find_project`, `switch_url`, `with_project`, `scope_note`). Views e o context processor só chamam esse serviço; o resultado é memorizado na requisição.
- **Parâmetro `wp`**: já era o filtro de tarefas, então `filter_tasks` é reaproveitado (o decorador `dashboard.workspace.scoped` injeta o valor resolvido). `projeto` continua significando workspace.
- **Persistência**: sessão (`{workspace_id: projeto_id}`), gravada apenas em GET.
- **Troca de projeto = navegação normal** (links). Em páginas de um registro (detalhe/edição), leva à listagem do módulo ou ao projeto escolhido.
- **Criação rápida**: `workprojects:quick` devolve o parcial para o `<dialog>` existente; sucesso responde `HX-Redirect`.
- **Cabeçalho**: o seletor é incluído por `components/navigation/topbar.html` quando há `ws_project`; a 390px vira botão só com ícone e a lista ocupa a largura da tela.

## Constituição
Simplicidade (sem estado no cliente além de `history.replaceState`), isolamento por `owner`, componentes e tokens do Design System, testes obrigatórios. Sem violações.
