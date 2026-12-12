# Constituição do Neo

## Princípios

1. **Simplicidade primeiro.** Sem microserviços, filas ou SPA. Django monolítico modular + Templates + HTMX. Só adicionar complexidade com necessidade comprovada.
2. **Segurança por padrão.** Autenticação obrigatória; toda consulta filtrada por `owner` (isolamento por usuário); CSRF ativo; senhas com hashers do Django; segredos **da aplicação** só via variáveis de ambiente; credenciais **de integração informadas pelo usuário** só criptografadas no banco, com chave em variável de ambiente, e nunca exibidas nem registradas em log; nunca `DEBUG=True` em produção.
3. **Domínios independentes.** Um app Django por domínio (`accounts`, `dashboard`, `projects` (workspaces), `workprojects`, `meetings`, `tasks`, `integrations`, `calendar_app`, `notes`, `goals`, `analytics`, `core`). Dependências fluem para `core`; ciclos são proibidos.
4. **Teste obrigatório.** Todo módulo entregue possui testes de modelo, view/isolamento e formulários. `manage.py test` deve passar antes de qualquer merge.
5. **Interface em pt-BR.** Todo texto visível ao usuário em português brasileiro; `LANGUAGE_CODE=pt-br`, fuso `America/Sao_Paulo`.
6. **Interface consistente.** Tabler UI como fundação técnica; a identidade Neo vive no Design System (princípio 9); responsiva; tema claro/escuro; formulários enxutos.
7. **Spec-Driven.** Mudanças funcionais começam em `specs/`. Spec → plano → tarefas → implementação; divergências atualizam a spec.
8. **Entrega incremental.** Ordem: contas → tipos de projeto → projetos → tarefas → dashboard; depois calendário, notas, metas, métricas.
9. **Consistência visual e reutilização (Neo Design System).** O Neo Design System (`docs/design-system/`, catálogo em `/design-system/`) é a **fonte única de verdade visual**.
   - Toda interface usa os layouts compartilhados (`templates/layouts/`), os padrões de página (`templates/patterns/`) e os componentes de `templates/components/`; sem sidebars, topbars ou identidades visuais próprias por módulo.
   - Valores visuais (cor, espaçamento, raio, tipografia, sombra) vêm exclusivamente dos tokens `--neo-*` em `static/neo/css/`; cores literais e `style=` estático são proibidos.
   - Novos componentes exigem justificativa, documentação em `docs/design-system/components.md` e entrada na UI Gallery.
   - Alterações visuais respeitam acessibilidade (WCAG 2.2 AA), responsividade (390–1920px) e os temas claro e escuro, com estados vazio, erro, carregamento e validação.
   - **Nenhuma funcionalidade é considerada concluída sem conformidade visual** (checklist em `docs/design-system/contribution-guide.md`; `apps/core/tests_design_system.py` deve passar).

## Governança
Esta constituição prevalece sobre preferências locais. Emendas exigem atualização deste arquivo e das specs afetadas.

**Versão**: 1.2.0 | **Ratificada**: 2026-12-11
