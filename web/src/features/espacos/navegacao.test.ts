import { describe, expect, it } from 'vitest';

import { Icons } from '@/components/icons';
import { navegacaoDoEspaco } from './navegacao';

describe('0042 AC-2, AC-3, AC-4, AC-8: catálogo de navegação do Espaço Trabalho', () => {
  it('AC-2: retorna exatamente os 9 grupos e subitens na ordem especificada com ícones válidos', () => {
    const entradas = navegacaoDoEspaco('trabalho', 'e1');
    expect(entradas.map((e) => e.titulo)).toEqual([
      'Home',
      'Projetos',
      'Entregas',
      'Clientes',
      'Orçamentos',
      'Agentes & Skills',
      'Insights',
      'Integrações',
      'Configurações'
    ]);

    const subitensPorGrupo = entradas
      .filter((e) => e.kind === 'grupo')
      .map((g) => ({ titulo: g.titulo, itens: g.itens.map((i) => i.titulo) }));

    expect(subitensPorGrupo).toEqual([
      { titulo: 'Home', itens: ['Dashboard', 'Tarefas', 'Prazos', 'Épicos', 'Reuniões'] },
      {
        titulo: 'Projetos',
        itens: ['Todos os Projetos', 'Criar novo Projeto', 'Configurações']
      },
      {
        titulo: 'Entregas',
        itens: ['Dashboard', 'Roadmap', 'Git', 'Deploys', 'Configurações']
      },
      { titulo: 'Clientes', itens: ['Dashboard', 'Clientes', 'Cadastrar', 'Configurações'] },
      {
        titulo: 'Orçamentos',
        itens: ['Dashboard', 'Saldo', 'Receitas', 'Despesas', 'Configurações']
      },
      {
        titulo: 'Agentes & Skills',
        itens: ['Agentes', 'Skills', 'Workflows', 'Automações', 'Configurações']
      },
      { titulo: 'Insights', itens: ['Analytics', 'Relatórios'] }
    ]);

    for (const entrada of entradas) {
      expect(Icons[entrada.icone]).toBeDefined();
      if (entrada.kind === 'grupo') {
        for (const item of entrada.itens) {
          expect(Icons[item.icone]).toBeDefined();
        }
      }
    }
  });

  it('AC-3: apenas o grupo Home inicia expandido; os demais 6 grupos iniciam recolhidos', () => {
    const grupos = navegacaoDoEspaco('trabalho', 'e1').filter((e) => e.kind === 'grupo');
    expect(grupos.map((g) => [g.titulo, g.expandidoPorPadrao])).toEqual([
      ['Home', true],
      ['Projetos', false],
      ['Entregas', false],
      ['Clientes', false],
      ['Orçamentos', false],
      ['Agentes & Skills', false],
      ['Insights', false]
    ]);
  });

  it('AC-4: Home → Dashboard, Home → Tarefas, Projetos → Todos os Projetos, Criar novo Projeto e Configurações são navegáveis; os demais itens têm emBreve=true e sem href', () => {
    const entradas = navegacaoDoEspaco('trabalho', 'e1');
    const todosItens = entradas.flatMap((e) => (e.kind === 'grupo' ? e.itens : [e]));
    const navegaveis = todosItens.filter((item) => !item.emBreve);
    const emBreve = todosItens.filter((item) => item.emBreve);

    expect(navegaveis).toHaveLength(12);
    expect(navegaveis[0]).toMatchObject({
      titulo: 'Dashboard',
      href: '/dashboard/espacos/e1',
      emBreve: false
    });
    expect(navegaveis[1]).toMatchObject({
      titulo: 'Tarefas',
      href: '/dashboard/espacos/e1/tarefas',
      emBreve: false
    });
    expect(navegaveis[2]).toMatchObject({
      titulo: 'Prazos',
      href: '/dashboard/espacos/e1/prazos',
      emBreve: false
    });
    expect(navegaveis[3]).toMatchObject({
      titulo: 'Épicos',
      href: '/dashboard/espacos/e1/epicos',
      emBreve: false
    });
    expect(navegaveis[4]).toMatchObject({
      titulo: 'Reuniões',
      href: '/dashboard/espacos/e1/reunioes',
      emBreve: false
    });
    expect(navegaveis[5]).toMatchObject({
      titulo: 'Todos os Projetos',
      href: '/dashboard/espacos/e1/projetos',
      emBreve: false
    });
    expect(navegaveis[6]).toMatchObject({
      titulo: 'Criar novo Projeto',
      href: '/dashboard/espacos/e1/projetos/novo',
      emBreve: false
    });
    expect(navegaveis[7]).toMatchObject({
      titulo: 'Configurações',
      href: '/dashboard/espacos/e1/projetos/configuracoes',
      emBreve: false
    });
    // 0050: Orçamentos → Dashboard, Saldo, Receitas e Despesas são navegáveis.
    expect(navegaveis.slice(8).map((i) => [i.titulo, i.href])).toEqual([
      ['Dashboard', '/dashboard/espacos/e1/orcamentos'],
      ['Saldo', '/dashboard/espacos/e1/orcamentos/saldo'],
      ['Receitas', '/dashboard/espacos/e1/orcamentos/receitas'],
      ['Despesas', '/dashboard/espacos/e1/orcamentos/despesas']
    ]);
    expect(emBreve).toHaveLength(todosItens.length - 12);
    for (const item of emBreve) {
      expect(item.href).toBeUndefined();
      expect(item.emBreve).toBe(true);
    }
  });

  it('AC-6: usa o id do Espaço Trabalho atual e preserva navegação padrão nos outros tipos', () => {
    const trabalhoOutro = navegacaoDoEspaco('trabalho', 't2');
    const home = trabalhoOutro[0];
    expect(home.kind).toBe('grupo');
    if (home.kind === 'grupo') {
      expect(home.itens[0].href).toBe('/dashboard/espacos/t2');
    }

    // 0049: Estudos e Hobbies têm só Home (Dashboard e Tarefas avulsas).
    for (const tipo of ['estudos', 'hobbies'] as const) {
      const nav = navegacaoDoEspaco(tipo, 'esp-9');
      expect(nav).toHaveLength(1);
      const home = nav[0];
      expect(home.kind).toBe('grupo');
      if (home.kind === 'grupo') {
        expect(home.itens.map((i) => [i.titulo, i.href])).toEqual([
          ['Dashboard', '/dashboard/espacos/esp-9'],
          ['Tarefas', '/dashboard/espacos/esp-9/tarefas'],
          ['Prazos', '/dashboard/espacos/esp-9/prazos']
        ]);
      }
    }
  });

  it('0049: Pessoal tem Home e Projetos; Orçamentos (de projetos) fica no Trabalho', () => {
    const nav = navegacaoDoEspaco('pessoal', 'p1');
    expect(nav.map((e) => e.titulo)).toEqual(['Home', 'Projetos']);
    expect(navegacaoDoEspaco('trabalho', 'x').map((e) => e.titulo)).toContain('Orçamentos');
  });
});
