# Constituição do Neo

## Princípios

1. **Simplicidade primeiro.** Sem microserviços, filas ou SPA. Django monolítico modular + Templates + HTMX. Só adicionar complexidade com necessidade comprovada.
2. **Segurança por padrão.** Autenticação obrigatória; toda consulta filtrada por `owner` (isolamento por usuário); CSRF ativo; senhas com hashers do Django; segredos só via variáveis de ambiente; nunca `DEBUG=True` em produção.
3. **Domínios independentes.** Um app Django por domínio (`accounts`, `dashboard`, `projects`, `tasks`, `calendar_app`, `notes`, `goals`, `analytics`, `core`). Dependências fluem para `core`; ciclos são proibidos.
4. **Teste obrigatório.** Todo módulo entregue possui testes de modelo, view/isolamento e formulários. `manage.py test` deve passar antes de qualquer merge.
5. **Interface em pt-BR.** Todo texto visível ao usuário em português brasileiro; `LANGUAGE_CODE=pt-br`, fuso `America/Sao_Paulo`.
6. **Interface consistente.** Tabler UI como design system; componentes reutilizáveis em `templates/components/`; responsiva; tema claro/escuro; formulários enxutos.
7. **Spec-Driven.** Mudanças funcionais começam em `specs/`. Spec → plano → tarefas → implementação; divergências atualizam a spec.
8. **Entrega incremental.** Ordem: contas → tipos de projeto → projetos → tarefas → dashboard; depois calendário, notas, metas, métricas.

## Governança
Esta constituição prevalece sobre preferências locais. Emendas exigem atualização deste arquivo e das specs afetadas.

**Versão**: 1.0.0 | **Ratificada**: 2026-12-11
