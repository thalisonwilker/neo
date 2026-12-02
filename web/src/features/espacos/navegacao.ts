import type { IconName } from '@/components/icons';
import type { TipoEspaco } from '@/lib/api';
import { rotaDoEspaco } from './perfis';

export interface ItemNavegacaoEspaco {
  id: string;
  titulo: string;
  icone: IconName;
  href?: string;
  emBreve?: boolean;
}

export type EntradaNavegacaoEspaco =
  | {
      kind: 'grupo';
      id: string;
      titulo: string;
      icone: IconName;
      expandidoPorPadrao: boolean;
      itens: readonly ItemNavegacaoEspaco[];
    }
  | {
      kind: 'item';
      id: string;
      titulo: string;
      icone: IconName;
      href?: string;
      emBreve?: boolean;
    };

function navegacaoTrabalho(espacoId: string): readonly EntradaNavegacaoEspaco[] {
  return [
    {
      kind: 'grupo',
      id: 'home',
      titulo: 'Home',
      icone: 'home',
      expandidoPorPadrao: true,
      itens: [
        {
          id: 'dashboard',
          titulo: 'Dashboard',
          icone: 'dashboard',
          href: rotaDoEspaco(espacoId),
          emBreve: false
        },
        {
          id: 'tarefas',
          titulo: 'Tarefas',
          icone: 'checks',
          href: `${rotaDoEspaco(espacoId)}/tarefas`,
          emBreve: false
        },
        {
          id: 'prazos',
          titulo: 'Prazos',
          icone: 'clock',
          href: `${rotaDoEspaco(espacoId)}/prazos`,
          emBreve: false
        },
        {
          id: 'epicos',
          titulo: 'Épicos',
          icone: 'galleryVerticalEnd',
          href: `${rotaDoEspaco(espacoId)}/epicos`,
          emBreve: false
        },
        {
          id: 'reunioes',
          titulo: 'Reuniões',
          icone: 'calendar',
          href: `${rotaDoEspaco(espacoId)}/reunioes`,
          emBreve: false
        }
      ]
    },
    {
      kind: 'grupo',
      id: 'projetos',
      titulo: 'Projetos',
      icone: 'workspace',
      expandidoPorPadrao: false,
      itens: [
        {
          id: 'todos-projetos',
          titulo: 'Todos os Projetos',
          icone: 'workspace',
          href: `${rotaDoEspaco(espacoId)}/projetos`,
          emBreve: false
        },
        {
          id: 'criar-projeto',
          titulo: 'Criar novo Projeto',
          icone: 'plusCircle',
          href: `${rotaDoEspaco(espacoId)}/projetos/novo`,
          emBreve: false
        },
        {
          id: 'projetos-config',
          titulo: 'Configurações',
          icone: 'settings',
          href: `${rotaDoEspaco(espacoId)}/projetos/configuracoes`,
          emBreve: false
        }
      ]
    },
    {
      kind: 'grupo',
      id: 'entregas',
      titulo: 'Entregas',
      icone: 'rocket',
      expandidoPorPadrao: false,
      itens: [
        { id: 'entregas-dashboard', titulo: 'Dashboard', icone: 'dashboard', emBreve: true },
        { id: 'roadmap', titulo: 'Roadmap', icone: 'kanban', emBreve: true },
        { id: 'git', titulo: 'Git', icone: 'gitBranch', emBreve: true },
        { id: 'deploys', titulo: 'Deploys', icone: 'upload', emBreve: true },
        { id: 'entregas-config', titulo: 'Configurações', icone: 'settings', emBreve: true }
      ]
    },
    {
      kind: 'grupo',
      id: 'clientes',
      titulo: 'Clientes',
      icone: 'teams',
      expandidoPorPadrao: false,
      itens: [
        { id: 'clientes-dashboard', titulo: 'Dashboard', icone: 'dashboard', emBreve: true },
        { id: 'clientes-lista', titulo: 'Clientes', icone: 'teams', emBreve: true },
        { id: 'clientes-cadastrar', titulo: 'Cadastrar', icone: 'userPen', emBreve: true },
        { id: 'clientes-config', titulo: 'Configurações', icone: 'settings', emBreve: true }
      ]
    },
    {
      kind: 'grupo',
      id: 'orcamentos',
      titulo: 'Orçamentos',
      icone: 'wallet',
      expandidoPorPadrao: false,
      itens: [
        {
          id: 'orcamentos-dashboard',
          titulo: 'Dashboard',
          icone: 'dashboard',
          href: `${rotaDoEspaco(espacoId)}/orcamentos`,
          emBreve: false
        },
        {
          id: 'saldo',
          titulo: 'Saldo',
          icone: 'creditCard',
          href: `${rotaDoEspaco(espacoId)}/orcamentos/saldo`,
          emBreve: false
        },
        {
          id: 'receitas',
          titulo: 'Receitas',
          icone: 'trendingUp',
          href: `${rotaDoEspaco(espacoId)}/orcamentos/receitas`,
          emBreve: false
        },
        {
          id: 'despesas',
          titulo: 'Despesas',
          icone: 'trendingDown',
          href: `${rotaDoEspaco(espacoId)}/orcamentos/despesas`,
          emBreve: false
        },
        { id: 'orcamentos-config', titulo: 'Configurações', icone: 'settings', emBreve: true }
      ]
    },
    {
      kind: 'grupo',
      id: 'agentes-skills',
      titulo: 'Agentes & Skills',
      icone: 'robot',
      expandidoPorPadrao: false,
      itens: [
        { id: 'agentes', titulo: 'Agentes', icone: 'robot', emBreve: true },
        { id: 'skills', titulo: 'Skills', icone: 'sparkles', emBreve: true },
        { id: 'workflows', titulo: 'Workflows', icone: 'adjustments', emBreve: true },
        { id: 'automacoes', titulo: 'Automações', icone: 'logo', emBreve: true },
        { id: 'agentes-config', titulo: 'Configurações', icone: 'settings', emBreve: true }
      ]
    },
    {
      kind: 'grupo',
      id: 'insights',
      titulo: 'Insights',
      icone: 'chartBar',
      expandidoPorPadrao: false,
      itens: [
        { id: 'analytics', titulo: 'Analytics', icone: 'chartBar', emBreve: true },
        { id: 'relatorios', titulo: 'Relatórios', icone: 'post', emBreve: true }
      ]
    },
    {
      kind: 'item',
      id: 'integracoes',
      titulo: 'Integrações',
      icone: 'plug',
      emBreve: true
    },
    {
      kind: 'item',
      id: 'configuracoes',
      titulo: 'Configurações',
      icone: 'settings',
      emBreve: true
    }
  ];
}

function grupoHome(
  espacoId: string,
  itens: readonly ItemNavegacaoEspaco[]
): EntradaNavegacaoEspaco {
  return {
    kind: 'grupo',
    id: 'home',
    titulo: 'Home',
    icone: 'home',
    expandidoPorPadrao: true,
    itens
  };
}

function itensBase(espacoId: string): ItemNavegacaoEspaco[] {
  return [
    {
      id: 'dashboard',
      titulo: 'Dashboard',
      icone: 'dashboard',
      href: rotaDoEspaco(espacoId),
      emBreve: false
    },
    {
      id: 'tarefas',
      titulo: 'Tarefas',
      icone: 'checks',
      href: `${rotaDoEspaco(espacoId)}/tarefas`,
      emBreve: false
    },
    {
      id: 'prazos',
      titulo: 'Prazos',
      icone: 'clock',
      href: `${rotaDoEspaco(espacoId)}/prazos`,
      emBreve: false
    }
  ];
}

/** 0049: Pessoal tem Tarefas vinculadas a Projetos. */
function navegacaoPessoal(espacoId: string): readonly EntradaNavegacaoEspaco[] {
  return [
    grupoHome(espacoId, itensBase(espacoId)),
    {
      kind: 'grupo',
      id: 'projetos',
      titulo: 'Projetos',
      icone: 'workspace',
      expandidoPorPadrao: false,
      itens: [
        {
          id: 'todos-projetos',
          titulo: 'Todos os Projetos',
          icone: 'workspace',
          href: `${rotaDoEspaco(espacoId)}/projetos`,
          emBreve: false
        },
        {
          id: 'criar-projeto',
          titulo: 'Criar novo Projeto',
          icone: 'plusCircle',
          href: `${rotaDoEspaco(espacoId)}/projetos/novo`,
          emBreve: false
        }
      ]
    }
  ];
}

/** 0049: Estudos e Hobbies têm Tarefas avulsas, sem Projetos. */
function navegacaoComTarefasAvulsas(espacoId: string): readonly EntradaNavegacaoEspaco[] {
  return [grupoHome(espacoId, itensBase(espacoId))];
}

const CATALOGO_NAVEGACAO: Record<
  TipoEspaco,
  (espacoId: string) => readonly EntradaNavegacaoEspaco[]
> = {
  trabalho: navegacaoTrabalho,
  estudos: navegacaoComTarefasAvulsas,
  hobbies: navegacaoComTarefasAvulsas,
  pessoal: navegacaoPessoal
};

/**
 * Catálogo extensível de navegação contextual por TipoEspaco (spec 0042, AC-2 a AC-4, AC-6, AC-8).
 */
export function navegacaoDoEspaco(
  tipo: TipoEspaco,
  espacoId: string
): readonly EntradaNavegacaoEspaco[] {
  return CATALOGO_NAVEGACAO[tipo](espacoId);
}
