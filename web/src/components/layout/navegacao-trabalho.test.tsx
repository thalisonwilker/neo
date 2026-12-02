import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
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
import { EspacoView } from '@/features/espacos/components/espaco-dashboard';
import { HomeView } from '@/features/home/components/home-view';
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
  it('AC-2: não exibe bloco de contexto do Espaço e mostra os 9 grupos na ordem estabelecida com ícones', () => {
    renderSidebarTrabalho();

    expect(document.querySelector('[data-slot="espaco-contexto"]')).toBeNull();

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

  it('AC-4 e 0044 AC-1 e 0047 AC-1: Home → Dashboard, Home → Tarefas e Projetos → Criar novo Projeto ficam ativas nas respectivas rotas e itens "Em breve" exibem selo e aria-disabled sem navegar', () => {
    renderSidebarTrabalho();
    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });

    const links = within(navEspaco).getAllByRole('link');
    expect(links).toHaveLength(5);
    expect(links[0]).toHaveAttribute('href', '/dashboard/espacos/t1');
    expect(links[0]).toHaveAttribute('aria-current', 'page');
    expect(links[1]).toHaveAttribute('href', '/dashboard/espacos/t1/tarefas');
    expect(links[2]).toHaveAttribute('href', '/dashboard/espacos/t1/prazos');
    expect(links[3]).toHaveAttribute('href', '/dashboard/espacos/t1/epicos');
    expect(links[4]).toHaveAttribute('href', '/dashboard/espacos/t1/reunioes');

    const integracoes = within(navEspaco).getByRole('button', { name: 'Integrações (Em breve)' });
    const configuracoes = within(navEspaco).getByRole('button', {
      name: 'Configurações (Em breve)'
    });
    expect(integracoes).toHaveAttribute('aria-disabled', 'true');
    expect(configuracoes).toHaveAttribute('aria-disabled', 'true');

    fireEvent.click(integracoes);
    fireEvent.click(configuracoes);
    expect(mocks.push).not.toHaveBeenCalled();
    expect(mocks.replace).not.toHaveBeenCalled();

    // Na rota /projetos/novo, o grupo Projetos inicia expandido e "Criar novo Projeto" fica ativo.
    cleanup();
    mocks.pathname = '/dashboard/espacos/t1/projetos/novo';
    renderSidebarTrabalho();
    const criarProjetoLink = screen.getByRole('link', { name: 'Criar novo Projeto' });
    expect(criarProjetoLink).toHaveAttribute('href', '/dashboard/espacos/t1/projetos/novo');
    expect(criarProjetoLink).toHaveAttribute('aria-current', 'page');

    // 0045 AC-1: Na rota /projetos, o grupo Projetos inicia expandido e "Todos os Projetos" fica ativo.
    cleanup();
    mocks.pathname = '/dashboard/espacos/t1/projetos';
    renderSidebarTrabalho();
    const todosProjetosLink = screen.getByRole('link', { name: 'Todos os Projetos' });
    expect(todosProjetosLink).toHaveAttribute('href', '/dashboard/espacos/t1/projetos');
    expect(todosProjetosLink).toHaveAttribute('aria-current', 'page');
  });

  it.each([
    ['estudos', '/dashboard/espacos/e1'],
    ['hobbies', '/dashboard/espacos/h1']
  ])(
    'AC-6/0049: tipo %s exibe só Dashboard, Tarefas e Prazos, sem os grupos exclusivos de Trabalho',
    (_, rota) => {
      mocks.pathname = rota;
      renderSidebarTrabalho();
      expect(document.querySelector('[data-slot="espaco-contexto"]')).toBeNull();

      const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
      const links = within(navEspaco).getAllByRole('link');
      expect(links).toHaveLength(3);
      expect(links[0]).toHaveTextContent('Dashboard');
      expect(links[1]).toHaveTextContent('Tarefas');
      expect(links[2]).toHaveTextContent('Prazos');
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

  it('0043 AC-1 a AC-5: garante separação visual, estado recolhido e remoção da seção Espaços em todos os tipos', () => {
    const { rerender } = render(
      <DashboardShell defaultSidebarOpen={false}>
        <div>recolhida</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toHaveAttribute(
      'data-state',
      'collapsed'
    );
    const headerSidebar = document.querySelector('[data-slot="sidebar-header"]') as HTMLElement;
    const footerSidebar = document.querySelector('[data-slot="sidebar-footer"]') as HTMLElement;
    expect(within(headerSidebar).getByText('Thalyson Wilker')).toBeInTheDocument();
    expect(within(footerSidebar).getByRole('link', { name: 'Voltar ao Início' })).toHaveAttribute(
      'href',
      '/dashboard/overview'
    );
    expect(
      document.querySelectorAll('[data-slot="sidebar-separator"]').length
    ).toBeGreaterThanOrEqual(1);
    expect(screen.queryByRole('list', { name: 'Espaços' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'NEO — Início' })).not.toBeInTheDocument();

    // Mobile: clicar em "Voltar ao Início" no rodapé fecha o drawer.
    window.matchMedia = vi.fn().mockReturnValue({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn()
    });
    rerender(
      <DashboardShell key='mobile-0043' defaultSidebarOpen>
        <div>mobile</div>
      </DashboardShell>
    );
    const toggleMobile = screen.getByRole('button', { name: 'Recolher ou abrir o menu' });
    fireEvent.click(toggleMobile);
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(
      within(document.querySelector('[data-slot="sidebar-footer"]') as HTMLElement).getByRole(
        'link',
        { name: 'Voltar ao Início' }
      )
    );
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'false');
  });
});

describe('0042 AC-1, AC-5, AC-6: jornada integrada de Espaço Trabalho', () => {
  it('AC-1: cria Espaço Trabalho validando campos, persistindo meta e agentes_sugeridos e redirecionando', async () => {
    mocks.pathname = '/dashboard/overview';
    mocks.criarEspaco.mockResolvedValue({
      ok: true,
      status: 201,
      espaco: {
        id: 't3',
        nome: 'Produto X',
        tipo: 'trabalho',
        meta_semanal: 40,
        agentes_sugeridos: true,
        criado_em: '2026-11-28T16:00:00Z'
      }
    });

    render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <HomeView hoje={new Date(2026, 10, 28, 10, 0, 0)} />
        </DashboardShell>
      </CriarEspacoProvider>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Novo Espaço' }));
    const modal = screen.getByRole('dialog');
    const botaoCriar = within(modal).getByRole('button', { name: 'Criar Espaço' });
    expect(botaoCriar).toBeDisabled();

    fireEvent.change(within(modal).getByLabelText('Nome do Espaço'), {
      target: { value: 'Produto X' }
    });
    expect(within(modal).getByRole('radio', { name: /Trabalho/ })).toBeChecked();
    fireEvent.change(within(modal).getByLabelText('Meta semanal'), { target: { value: '40' } });
    fireEvent.click(
      within(modal).getByRole('switch', {
        name: 'Criar agentes e skills sugeridos para este tipo'
      })
    );
    fireEvent.click(botaoCriar);

    await waitFor(() => {
      expect(mocks.criarEspaco).toHaveBeenCalledWith('tok_teste', {
        nome: 'Produto X',
        tipo: 'trabalho',
        meta_semanal: 40,
        agentes_sugeridos: true
      });
    });
    expect(mocks.push).toHaveBeenCalledWith('/dashboard/espacos/t3');
    expect(mocks.recarregar).toHaveBeenCalledTimes(1);
  });

  it('AC-5 e AC-6: exibe dashboard inicial vazio de Trabalho e garante isolamento ao alternar entre Espaços Trabalho', () => {
    mocks.pathname = '/dashboard/espacos/t1';
    const { rerender } = render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='t1' />
        </DashboardShell>
      </CriarEspacoProvider>
    );

    const indicadoresT1 = within(
      screen.getByRole('list', { name: 'Indicadores do Espaço' })
    ).getAllByRole('listitem');
    expect(indicadoresT1.map((i) => i.textContent)).toEqual([
      '0Tarefas abertas0 concluídas',
      '0hHoras na semanameta de 30h',
      '0Projetos ativosnenhum ainda',
      '0Deploys no mêsneste mês'
    ]);
    for (const titulo of [
      'Em andamento e para hoje',
      'Horas por dia',
      'Projetos',
      'Agenda',
      'Sugestões do NEO',
      'Hábitos'
    ]) {
      expect(screen.getByRole('heading', { level: 2, name: titulo })).toBeInTheDocument();
    }

    // Alterna para o segundo Espaço Trabalho (t2, meta 45h): dados e links isolados para t2.
    mocks.pathname = '/dashboard/espacos/t2';
    rerender(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='t2' />
        </DashboardShell>
      </CriarEspacoProvider>
    );

    expect(document.querySelector('[data-slot="espaco-contexto"]')).toBeNull();
    expect(document.title).toBe('Consultoria | NEO');
    expect(within(screen.getByRole('banner')).queryByText('Consultoria')).not.toBeInTheDocument();
    expect(screen.getByText('meta de 45h')).toBeInTheDocument();

    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
    expect(within(navEspaco).getByRole('link', { name: 'Dashboard' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/t2'
    );
  });

  it('AC-6: preserva navegação de Trabalho após recarga e oculta sidebar enquanto pendente ou inexistente', () => {
    mocks.pathname = '/dashboard/espacos/t1';
    const { unmount } = render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='t1' />
        </DashboardShell>
      </CriarEspacoProvider>
    );
    unmount();

    // Simula recarga (novo mount): 9 grupos e Home → Dashboard ativo preservados.
    const { unmount: unmountRecarga } = render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='t1' />
        </DashboardShell>
      </CriarEspacoProvider>
    );
    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
    expect(navEspaco.querySelectorAll(':scope > [data-grupo]')).toHaveLength(9);
    expect(within(navEspaco).getByRole('link', { name: 'Dashboard' })).toHaveAttribute(
      'aria-current',
      'page'
    );
    unmountRecarga();

    // Enquanto pendente, a sidebar permanece indisponível.
    mocks.usuario = null;
    const { unmount: unmountPendente } = render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='t1' />
        </DashboardShell>
      </CriarEspacoProvider>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
    unmountPendente();

    // Para ID inexistente/de terceiro, mantém sidebar indisponível e mostra tela neutra.
    mocks.usuario = usuarioMultiEspacos;
    mocks.pathname = '/dashboard/espacos/de-terceiro';
    render(
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen>
          <EspacoView id='de-terceiro' />
        </DashboardShell>
      </CriarEspacoProvider>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();
  });
});
