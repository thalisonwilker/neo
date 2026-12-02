import { render, screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/espacos/e2',
  usuario: null as UsuarioDTO | null
}));

// Clerk e Next simulados: nenhuma chamada externa real.
vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: vi.fn() }),
  useClerk: () => ({ signOut: vi.fn() }),
  useUser: () => ({
    user: { fullName: 'Thalyson', imageUrl: '', emailAddresses: [{ emailAddress: 'd@neo.app' }] }
  })
}));
vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() })
}));
vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => (mocks.usuario ? { usuario: mocks.usuario, recarregar: vi.fn() } : null)
}));

import AppSidebar from '@/components/layout/app-sidebar';
import Header from '@/components/layout/header';
import { SidebarProvider } from '@/components/ui/sidebar';
import { EspacoView, SUGESTOES_DO_NEO } from './espaco-dashboard';

const espaco = (parcial: Partial<EspacoDTO> & Pick<EspacoDTO, 'id' | 'tipo'>): EspacoDTO => ({
  nome: `Espaço ${parcial.id}`,
  criado_em: '2026-11-22T12:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false,
  ...parcial
});

const usuarioBase = (espacos: EspacoDTO[]): UsuarioDTO => ({
  id: 'u1',
  email: 'dev@neo.app',
  nome_exibicao: 'Thalyson',
  primeiro_acesso_concluido: true,
  espacos
});

beforeEach(() => {
  mocks.pathname = '/dashboard/espacos/e2';
  window.matchMedia = vi.fn().mockReturnValue({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn()
  });
  mocks.usuario = usuarioBase([
    espaco({ id: 'e1', nome: 'Neo', tipo: 'trabalho', criado_em: '2026-11-22T10:00:00Z' }),
    espaco({
      id: 'e2',
      nome: 'Novo Espaço de trabalho',
      tipo: 'trabalho',
      criado_em: '2026-11-22T11:00:00Z'
    })
  ]);
});

describe('0040 AC-13: dashboard vazio do Espaço', () => {
  it('mostra os 4 indicadores e os 6 cartões vazios sem cabeçalho redundante no corpo', () => {
    render(<EspacoView id='e2' />);
    expect(screen.queryByRole('heading', { level: 1 })).not.toBeInTheDocument();
    expect(screen.queryByText(/visão geral do Espaço/)).not.toBeInTheDocument();

    const indicadores = within(screen.getByRole('list', { name: 'Indicadores do Espaço' }))
      .getAllByRole('listitem')
      .map((i) => i.textContent);
    expect(indicadores).toEqual([
      '0Tarefas abertas0 concluídas',
      '0hHoras na semanameta de 30h',
      '0Projetos ativosnenhum ainda',
      '0Deploys no mêsneste mês'
    ]);

    const cartoes = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent);
    expect(cartoes).toEqual([
      'Em andamento e para hoje',
      'Horas por dia',
      'Projetos',
      'Agenda',
      'Sugestões do NEO',
      'Hábitos'
    ]);
    expect(screen.getByText('Nenhuma tarefa em andamento.')).toBeInTheDocument();
    expect(screen.getByText('0h na semana')).toBeInTheDocument();
    expect(document.querySelectorAll('[data-horas="0"]')).toHaveLength(7);
    expect(screen.getByText('Nenhum projeto ainda.')).toBeInTheDocument();
    expect(screen.getByText('Nenhum compromisso agendado.')).toBeInTheDocument();
    for (const sugestao of SUGESTOES_DO_NEO) {
      expect(screen.getByText(sugestao)).toBeInTheDocument();
    }
    expect(screen.queryByRole('button', { name: 'Fazer' })).not.toBeInTheDocument();
    expect(screen.getByText('Os hábitos deste Espaço aparecem aqui.')).toBeInTheDocument();
    expect(document.title).toBe('Novo Espaço de trabalho | NEO');
  });

  it('0044 AC-5: exibe contagem real de Projetos ativos quando maior que zero', () => {
    mocks.usuario = usuarioBase([
      espaco({ id: 'e2', nome: 'Consultoria', tipo: 'trabalho', projetos_ativos: 2 })
    ]);
    render(<EspacoView id='e2' />);
    const indicadores = within(screen.getByRole('list', { name: 'Indicadores do Espaço' }))
      .getAllByRole('listitem')
      .map((i) => i.textContent);
    expect(indicadores[2]).toBe('2Projetos ativos2 ativos');
    expect(screen.getByText('2 projetos ativos neste Espaço.')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Criar novo Projeto' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/e2/projetos/novo'
    );
  });

  it.each([
    ['estudos', 'Estudos', '#38BDF8', '0 diasSequência de estudoneste mês', 10],
    ['hobbies', 'Hobbies', '#A78BFA', '0Sessões na semananeste mês', 8],
    ['pessoal', 'Pessoal', '#F472B6', '0Tarefas atrasadascom prazo vencido', 8]
  ] as const)('tipo %s usa a cor e o 4º indicador do tipo', (tipo, rotulo, cor, quarto, meta) => {
    mocks.usuario = usuarioBase([espaco({ id: 'e9', tipo, meta_semanal: meta })]);
    const { container } = render(<EspacoView id='e9' />);
    expect(screen.queryByText(`${rotulo} · visão geral do Espaço`)).not.toBeInTheDocument();
    expect((container.firstChild as HTMLElement).style.getPropertyValue('--cor-tipo')).toBe(cor);
    const itens = within(screen.getByRole('list', { name: 'Indicadores do Espaço' })).getAllByRole(
      'listitem'
    );
    expect(itens[1]).toHaveTextContent(`meta de ${meta}h`);
    // Estudos e Hobbies não têm Projetos: 3 indicadores; Pessoal mantém 4.
    expect(itens[itens.length - 1].textContent).toBe(quarto);
    expect(itens).toHaveLength(tipo === 'pessoal' ? 4 : 3);
  });

  it('no modo Espaço, o cabeçalho exibe apenas o controle da sidebar sem repetir o nome do Espaço', () => {
    render(
      <SidebarProvider defaultOpen>
        <Header />
      </SidebarProvider>
    );
    const banner = screen.getByRole('banner');
    expect(within(banner).getByRole('button', { name: 'Recolher ou abrir o menu' })).toBeVisible();
    expect(within(banner).queryByText('Novo Espaço de trabalho')).not.toBeInTheDocument();
  });
});

describe('0040 AC-14: Espaço inexistente', () => {
  it('mostra "Espaço não encontrado" com link para o Início', () => {
    render(<EspacoView id='de-outro-usuario' />);
    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Ir para o Início' })).toHaveAttribute(
      'href',
      '/dashboard/overview'
    );
    expect(screen.queryByText('Neo')).not.toBeInTheDocument();
  });
});

function renderSidebar() {
  return render(
    <SidebarProvider defaultOpen>
      <AppSidebar />
    </SidebarProvider>
  );
}

describe('0043 AC-3: seção Espaços removida da sidebar contextual', () => {
  it('não renderiza a marca NEO nem a lista de Espaços ou o item "Novo Espaço" na sidebar', () => {
    renderSidebar();
    expect(screen.queryByRole('link', { name: 'NEO — Início' })).not.toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'Espaços' })).not.toBeInTheDocument();
    expect(screen.queryByText('Novo Espaço')).not.toBeInTheDocument();
    expect(
      within(document.querySelector('[data-slot="sidebar-footer"]') as HTMLElement).getByRole(
        'link',
        { name: 'Voltar ao Início' }
      )
    ).toHaveAttribute('href', '/dashboard/overview');
  });
});
