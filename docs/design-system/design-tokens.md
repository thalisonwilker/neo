# Design tokens

Definidos em `static/neo/css/tokens.css` (invariantes) e `themes.css` (dependem do tema). **Nunca** use hex/rgb literais em templates ou CSS de componentes.

| Grupo | Tokens |
|---|---|
| Superfícies | `--neo-bg`, `--neo-sidebar`, `--neo-topbar`, `--neo-card`, `--neo-card-2`, `--neo-border` |
| Texto | `--neo-text`, `--neo-muted`, `--neo-disabled`, `--neo-on-primary` |
| Marca/estado | `--neo-primary`, `-success`, `-warning`, `-danger`, `-purple`, `-cyan`, `-orange` (+ `-rgb` para transparências: `rgba(var(--neo-success-rgb), .15)`) |
| Texto de estado (contraste AA) | `--neo-success-text`, `--neo-warning-text`, `--neo-danger-text` |
| Semânticos | `--neo-income`, `--neo-expense`, `--neo-planned`, `--neo-epic`, `--neo-general` |
| Interação | `--neo-hover`, `--neo-active-bg`, `--neo-focus`, `--neo-overlay` |
| Sombra | `--neo-shadow`, `--neo-shadow-lg` |
| Tipografia | `--neo-font`, `--neo-fs-*`, `--neo-fw-*`, `--neo-lh-*` |
| Espaço | `--neo-space-1…12` |
| Raios | `--neo-radius-sm/radius/lg/pill` |
| Dimensões | `--neo-sidebar-w`, `--neo-topbar-h`, `--neo-icon-box`, `--neo-control-h` |
| Movimento | `--neo-ease`, `--neo-dur-fast/dur/dur-slow` |
| Camadas | `--neo-z-*` |

Tema escuro: Background #0F172A, Sidebar #111827, Surface #162131, Border #293548, Primary #3B82F6, Texto #F1F5F9/#94A3B8.

**Cores de projetos/categorias** são dados do usuário: use somente via `hex_rgb` (filtro validado) e o atributo `style` mínimo `--c` / `background`; nunca invente cor em template.
