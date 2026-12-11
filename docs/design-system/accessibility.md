# Acessibilidade (WCAG 2.2 AA)

- Link "Pular para o conteúdo" e `<main id="main-content">`.
- Foco visível global (`:focus-visible` com `--neo-focus`).
- `<label for>` em todo campo; erros com `role="alert"`; ícones decorativos `aria-hidden`.
- Cores de texto de estado (`--neo-*-text`) garantem contraste; **cor nunca é a única pista** — use texto/ícone.
- `prefers-reduced-motion` desativa animações (utilities.css).
- Diálogos usam `<dialog>` nativo (foco preso, Esc).
- Tabelas em `.table-responsive`; gráficos com `role="img"` e `aria-label`.
