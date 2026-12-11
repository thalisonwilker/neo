# Interações

- **Modal/drawer** (`overlays/dialog.html` + `static/neo/js/interactions/dialogs.js`) para ações rápidas: tarefa, anotação, receita/despesa, status, compromisso. Conteúdo via HTMX em `#<id>-body`; abre ao receber conteúdo; Esc/clique no fundo fecham.
- **Página dedicada** para fluxos com várias etapas, formulários extensos ou operações críticas.
- **Feedback:** carregando (`.neo-spinner`, `.htmx-request`), sucesso/falha (alertas e `neoToast` / `HX-Trigger: {"neo:toast": "…"}`), validação (`.neo-field-error`), desabilitado. Formulários com `data-neo-submit` bloqueiam duplo envio.
- HTMX para atualizações parciais; mensagens do Django usam `feedback/alert.html`.
