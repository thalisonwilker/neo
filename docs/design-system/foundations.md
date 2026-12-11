# Fundamentos

- **Base técnica:** Tabler UI + Tabler Icons (arquivos originais nunca são alterados); a identidade Neo (Midnight Blue) é aplicada por tokens e componentes.
- **Tipografia:** Inter. Escala: título de página 28px/700 (`.neo-page-title`), seção 18px/600 (`.neo-section-title`), corpo 15px, label 13px/500, auxiliar 12px, números 22px/700 tabulares.
- **Espaçamento:** múltiplos de 4 — 4, 8, 12, 16, 20, 24, 32, 40, 48 (`--neo-space-*`). Sem valores arbitrários em páginas.
- **Semântica de cor** (sempre acompanhada de texto/ícone, nunca só cor):
  azul = informação geral · verde = sucesso/receita · vermelho = erro/despesa · amarelo = alerta/pendência/previsão · roxo = épicos/aportes · cinza = neutro.
- **Formatação pt-BR:** moeda via `money`, datas `d/m/Y`, horas `H:i`, fuso America/Sao_Paulo.
- **Temas:** escuro (padrão) e claro, persistidos em `localStorage` (`neo-theme`).
