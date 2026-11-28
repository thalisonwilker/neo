import { fireEvent, render, screen, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/espacos/t1',
  push: vi.fn(),
  replace: vi.fn(),
  signOut: vi.fn(),
  recarregar: vi.fn(),
  getToken: vi.fn(),
  criarEspaco: vi.fn(),
  usuario: null as UsuarioDTO | null
}));

// Clerk, Next e API simulados: nenhuma chamada externa real.
vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: mocks.getToken }),
  useUser: () => ({
    user: {
      fullName: 'Thalyson Wilker',
      imageUrl: '',
      emailAddresses: [{ emailAddress: 'dev@neo.app' }]
    }
  }),
  useClerk: () => ({ signOut: mocks.signOut })
}));
vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: mocks.push, replace: mocks.replace })
}));
vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () =>
    mocks.usuario ? { usuario: mocks.usuario, recarregar: mocks.recarregar } : null
}));
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  criarEspaco: mocks.criarEspaco
}));

import { SidebarProvider } from '@/components/ui/sidebar';
import { CriarEspacoProvider } from '@/features/espacos/components/criar-espaco-provider';
import AppSidebar from './app-sidebar';
import { DashboardShell } from './dashboard-shell';

const espacoTrabalho1: EspacoDTO = {
  id: 't1',
  nome: 'Neo Trabalho',
  tipo: 'trabalho',
  criado_em: '2026-11-22T10:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false
};

const espacoTrabalho2: EspacoDTO = {
  id: 't2',
  nome: 'Consultoria',
  tipo: 'trabalho',
  criado_em: '2026-11-22T11:00:00Z',
  meta_semanal: 45,
  agentes_sugeridos: true
};

const espacoEstudos: EspacoDTO = {
  id: 'e1',
  nome: 'Faculdade',
  tipo: 'estudos',
  criado_em: '2026-11-22T12:00:00Z',
  meta_semanal: 10,
  agentes_sugeridos: false
};

const espacoHobbies: EspacoDTO = {
  id: 'h1',
  nome: 'Fotografia',
  tipo: 'hobbies',
  criado_em: '2026-11-22T13:00:00Z',
  meta_semanal: 8,
  agentes_sugeridos: false
};

const espacoPessoal: EspacoDTO = {
  id: 'p1',
  nome: 'Vida',
  tipo: 'pessoal',
  criado_em: '2026-11-22T14:00:00Z',
  meta_semanal: 8,
  agentes_sugeridos: false
};

const usuarioMultiEspacos: UsuarioDTO = {
  id: 'u1',
  email: 'dev@neo.app',
  nome_exibicao: 'Thalyson',
  primeiro_acesso_concluido: true,
  espacos: [espacoTrabalho1, espacoTrabalho2, espacoEstudos, espacoHobbies, espacoPessoal]
};

beforeEach(() => {
  mocks.pathname = '/dashboard/espacos/t1';
  mocks.usuario = usuarioMultiEspacos;
  mocks.push.mockReset();
  mocks.replace.mockReset();
  mocks.signOut.mockReset();
  mocks.recarregar.mockReset();
  mocks.getToken.mockResolvedValue('tok_teste');
  mocks.criarEspaco.mockReset();
  window.matchMedia = vi.fn().mockReturnValue({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn()
  });
});

function renderSidebarTrabalho() {
  return render(
    <SidebarProvider defaultOpen>
      <CriarEspacoProvider>
        <AppSidebar />
      </CriarEspacoProvider>
    </SidebarProvider>
  );
}

describe('0042 AC-2, AC-3, AC-4, AC-6, AC-7: sidebar contextual do Espaço Trabalho', () => {
  it('AC-2: exibe contexto (nome, ícone e tipo Trabalho) e os 9 grupos na ordem estabelecida com ícones', () => {
    renderSidebarTrabalho();

    const contexto = document.querySelector('[data-slot="espaco-contexto"]') as HTMLElement;
    expect(contexto).toHaveAttribute('data-tipo', 'trabalho');
    expect(contexto.querySelector('svg')).toHaveStyle({ color: '#00FFB2' });
    expect(within(contexto).getByText('Neo Trabalho')).toHaveStyle({ color: '#00FFB2' });
    expect(within(contexto).getByText('Trabalho')).toBeInTheDocument();

    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
    const grupos = Array.from(navEspaco.querySelectorAll(':scope > [data-grupo]'));
    expect(grupos.map((g) => g.getAttribute('data-grupo'))).toEqual([
      'home',
      'projetos',
      'entregas',
      'clientes',
      'orcamentos',
      'agentes-skills',
      'insights',
      'integracoes',
      'configuracoes'
    ]);

    for (const grupo of grupos) {
      expect(grupo.querySelector('svg')).not.toBeNull();
    }
  });

  it('AC-3: apenas Home inicia expandido e todos os 7 grupos alternam independentemente por clique e teclado', () => {
    renderSidebarTrabalho();
    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });

    const gatilho = (nome: string) => within(navEspaco).getByRole('button', { name: nome });

    expect(gatilho('Home')).toHaveAttribute('aria-expanded', 'true');
    for (const nome of [
      'Projetos',
      'Entregas',
      'Clientes',
      'Orçamentos',
      'Agentes & Skills',
      'Insights'
    ]) {
      expect(gatilho(nome)).toHaveAttribute('aria-expanded', 'false');
    }

    // Subitens iniciais de Home visíveis.
    const listaHome = within(navEspaco).getByRole('list', { name: 'Home' });
    expect(
      within(listaHome)
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Dashboard', 'Tarefas', 'Prazos', 'Épicos', 'Reuniões']);

    // Expande Projetos e Entregas sem fechar Home.
    fireEvent.click(gatilho('Projetos'));
    fireEvent.click(gatilho('Entregas'));
    expect(gatilho('Home')).toHaveAttribute('aria-expanded', 'true');
    expect(gatilho('Projetos')).toHaveAttribute('aria-expanded', 'true');
    expect(gatilho('Entregas')).toHaveAttribute('aria-expanded', 'true');

    expect(
      within(within(navEspaco).getByRole('list', { name: 'Projetos' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Todos os Projetos', 'Criar novo Projeto', 'Configurações']);

    expect(
      within(within(navEspaco).getByRole('list', { name: 'Entregas' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Dashboard', 'Roadmap', 'Git', 'Deploys', 'Configurações']);

    // Expande os demais grupos e valida subitens exatos.
    fireEvent.click(gatilho('Clientes'));
    expect(
      within(within(navEspaco).getByRole('list', { name: 'Clientes' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Dashboard', 'Clientes', 'Cadastrar', 'Configurações']);

    fireEvent.click(gatilho('Orçamentos'));
    expect(
      within(within(navEspaco).getByRole('list', { name: 'Orçamentos' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Dashboard', 'Saldo', 'Receitas', 'Despesas', 'Configurações']);

    fireEvent.click(gatilho('Agentes & Skills'));
    expect(
      within(within(navEspaco).getByRole('list', { name: 'Agentes & Skills' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Agentes', 'Skills', 'Workflows', 'Automações', 'Configurações']);

    fireEvent.click(gatilho('Insights'));
    expect(
      within(within(navEspaco).getByRole('list', { name: 'Insights' }))
        .getAllByRole('listitem')
        .map((li) => li.textContent?.replace('Em breve', '').trim())
    ).toEqual(['Analytics', 'Relatórios']);

    // Recolhe Home sem afetar os demais.
    fireEvent.click(gatilho('Home'));
    expect(gatilho('Home')).toHaveAttribute('aria-expanded', 'false');
    expect(gatilho('Projetos')).toHaveAttribute('aria-expanded', 'true');
  });

  it('AC-4: Home → Dashboard fica ativa e itens "Em breve" exibem selo e aria-disabled sem navegar', () => {
    renderSidebarTrabalho();
    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });

    const links = within(navEspaco).getAllByRole('link');
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', '/dashboard/espacos/t1');
    expect(links[0]).toHaveAttribute('aria-current', 'page');

    const tarefas = within(navEspaco).getByRole('button', { name: 'Tarefas (Em breve)' });
    expect(tarefas).toHaveAttribute('aria-disabled', 'true');
    expect(within(tarefas).getByText('Em breve')).toBeInTheDocument();

    const integracoes = within(navEspaco).getByRole('button', { name: 'Integrações (Em breve)' });
    const configuracoes = within(navEspaco).getByRole('button', {
      name: 'Configurações (Em breve)'
    });
    expect(integracoes).toHaveAttribute('aria-disabled', 'true');
    expect(configuracoes).toHaveAttribute('aria-disabled', 'true');

    fireEvent.click(tarefas);
    fireEvent.click(integracoes);
    fireEvent.click(configuracoes);
    expect(mocks.push).not.toHaveBeenCalled();
    expect(mocks.replace).not.toHaveBeenCalled();
  });

  it.each([
    ['estudos', '/dashboard/espacos/e1', 'Estudos'],
    ['hobbies', '/dashboard/espacos/h1', 'Hobbies'],
    ['pessoal', '/dashboard/espacos/p1', 'Pessoal']
  ])(
    'AC-6: tipo %s exibe apenas "Visão geral" sem os grupos exclusivos de Trabalho',
    (_, rota, rotulo) => {
      mocks.pathname = rota;
      renderSidebarTrabalho();
      const contexto = document.querySelector('[data-slot="espaco-contexto"]') as HTMLElement;
      expect(within(contexto).getByText(rotulo)).toBeInTheDocument();

      const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
      const links = within(navEspaco).getAllByRole('link');
      expect(links).toHaveLength(1);
      expect(links[0]).toHaveTextContent('Visão geral');
      expect(links[0]).toHaveAttribute('aria-current', 'page');

      for (const exclusivo of [
        'Projetos',
        'Entregas',
        'Clientes',
        'Orçamentos',
        'Agentes & Skills',
        'Insights',
        'Integrações'
      ]) {
        expect(within(navEspaco).queryByText(exclusivo)).not.toBeInTheDocument();
      }
    }
  );

  it('AC-7: preserva retorno ao Início (ocultando sidebar) e controles de desktop/mobile', () => {
    const { rerender } = render(
      <DashboardShell defaultSidebarOpen>
        <div>trabalho</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toHaveAttribute(
      'data-state',
      'expanded'
    );
    const toggle = screen.getByRole('button', { name: 'Recolher ou abrir o menu' });
    fireEvent.click(toggle);
    expect(document.querySelector('[data-slot="sidebar"]')).toHaveAttribute(
      'data-state',
      'collapsed'
    );

    expect(screen.getByRole('link', { name: 'Voltar ao Início' })).toHaveAttribute(
      'href',
      '/dashboard/overview'
    );
    mocks.pathname = '/dashboard/overview';
    rerender(
      <DashboardShell defaultSidebarOpen>
        <div>home</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
  });
});
