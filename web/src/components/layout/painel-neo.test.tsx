import { fireEvent, render, screen, within } from '@testing-library/react';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/overview',
  push: vi.fn(),
  signOut: vi.fn(),
  usuario: null as UsuarioDTO | null
}));

// Clerk e Next simulados: nenhuma chamada externa real.
vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: vi.fn() }),
  useUser: () => ({
    user: {
      fullName: 'Thalyson Wilker',
      imageUrl: '',
      emailAddresses: [{ emailAddress: 'dev@neo.app' }]
    }
  }),
  useClerk: () => ({ signOut: mocks.signOut })
}));
vi.mock('@clerk/nextjs/server', () => ({ auth: { protect: vi.fn() } }));
vi.mock('@/components/themes/font.config', () => ({ fontVariables: '' }));
vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: mocks.push, replace: vi.fn() })
}));
vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => (mocks.usuario ? { usuario: mocks.usuario, recarregar: vi.fn() } : null)
}));

import { SidebarProvider } from '@/components/ui/sidebar';
import { metadata as rootMetadata } from '@/app/layout';
import { metadata as homeMetadata } from '@/app/dashboard/overview/page';
import { metadata as contaMetadata } from '@/app/dashboard/profile/[[...profile]]/page';
import AppSidebar from './app-sidebar';
import { DashboardShell } from './dashboard-shell';
import Header from './header';

const usuarioPadrao: UsuarioDTO = {
  id: 'u1',
  email: 'dev@neo.app',
  nome_exibicao: 'Thalyson',
  primeiro_acesso_concluido: true,
  espacos: [
    {
      id: 'e1',
      nome: 'Neo',
      tipo: 'trabalho',
      criado_em: '2026-11-22T10:00:00Z',
      meta_semanal: 30,
      agentes_sugeridos: false
    },
    {
      id: 'e2',
      nome: 'Faculdade',
      tipo: 'estudos',
      criado_em: '2026-11-22T11:00:00Z',
      meta_semanal: 10,
      agentes_sugeridos: false
    }
  ]
};

const src = (p: string) => resolve(process.cwd(), 'src', p);

beforeEach(() => {
  mocks.pathname = '/dashboard/overview';
  mocks.usuario = usuarioPadrao;
  mocks.push.mockReset();
  mocks.signOut.mockReset();
  // jsdom não implementa matchMedia (usado pelo menu lateral para detectar celular).
  window.matchMedia = vi.fn().mockReturnValue({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn()
  });
});

describe('0039 AC-1: páginas e APIs de exemplo deixam de existir', () => {
  it.each([
    'app/dashboard/product',
    'app/dashboard/users',
    'app/dashboard/kanban',
    'app/dashboard/chat',
    'app/dashboard/ai-chat',
    'app/dashboard/forms',
    'app/dashboard/react-query',
    'app/dashboard/elements',
    'app/dashboard/exclusive',
    'app/dashboard/billing',
    'app/dashboard/notifications',
    'app/dashboard/workspaces',
    'app/api'
  ])('a rota %s não existe', (rota) => {
    expect(existsSync(src(rota))).toBe(false);
  });

  it('só restam as páginas do Neo', () => {
    expect(existsSync(src('app/dashboard/overview/page.tsx'))).toBe(true);
    expect(existsSync(src('app/dashboard/profile/[[...profile]]/page.tsx'))).toBe(true);
    expect(existsSync(src('app/primeiro-acesso/page.tsx'))).toBe(true);
    expect(existsSync(src('app/boas-vindas/page.tsx'))).toBe(true);
  });
});

function renderSidebar() {
  return render(
    <SidebarProvider defaultOpen>
      <AppSidebar />
    </SidebarProvider>
  );
}

describe('0039 AC-2, 0041 AC-4 e 0043 AC-1 a AC-4: organização da sidebar contextual', () => {
  it('AC-1 a AC-4: exibe perfil no topo (sem marca NEO), contexto e navegação no meio (sem seção Espaços) e "Voltar ao Início" no rodapé', () => {
    mocks.pathname = '/dashboard/espacos/e1';
    renderSidebar();

    const headerSidebar = document.querySelector('[data-slot="sidebar-header"]') as HTMLElement;
    const contentSidebar = document.querySelector('[data-slot="sidebar-content"]') as HTMLElement;
    const footerSidebar = document.querySelector('[data-slot="sidebar-footer"]') as HTMLElement;

    expect(within(headerSidebar).getByText('Thalyson Wilker')).toBeInTheDocument();
    expect(within(headerSidebar).getByText('dev@neo.app')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'NEO — Início' })).not.toBeInTheDocument();

    const contexto = within(contentSidebar)
      .getByText('Neo')
      .closest('[data-slot="espaco-contexto"]') as HTMLElement;
    expect(contexto).toHaveAttribute('data-tipo', 'trabalho');
    expect(within(contexto).getByText('Neo')).toHaveStyle({ color: '#00FFB2' });
    expect(within(contexto).getByText('Trabalho')).toBeInTheDocument();

    const navEspaco = within(contentSidebar).getByRole('list', { name: 'Navegação do Espaço' });
    const dashboardLink = within(navEspaco).getByRole('link', { name: 'Dashboard' });
    expect(dashboardLink).toHaveAttribute('href', '/dashboard/espacos/e1');
    expect(dashboardLink).toHaveAttribute('aria-current', 'page');

    expect(screen.queryByRole('list', { name: 'Espaços' })).not.toBeInTheDocument();
    expect(screen.queryByText('Novo Espaço')).not.toBeInTheDocument();

    const voltarLink = within(footerSidebar).getByRole('link', { name: 'Voltar ao Início' });
    expect(voltarLink).toHaveAttribute('href', '/dashboard/overview');
    expect(within(footerSidebar).queryByText('Thalyson Wilker')).not.toBeInTheDocument();

    // Garante ordem DOM: header -> contexto -> navegação -> footer.
    expect(
      headerSidebar.compareDocumentPosition(contexto) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
    expect(
      contexto.compareDocumentPosition(navEspaco) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
    expect(
      navEspaco.compareDocumentPosition(footerSidebar) & Node.DOCUMENT_POSITION_FOLLOWING
    ).toBeTruthy();
    expect(screen.queryByText(/organiza/i)).not.toBeInTheDocument();
  });

  it('0041 AC-4 / 0042 AC-6 / 0043 AC-4: Espaço Estudos segue os 4 blocos e preserva item "Visão geral" ativo', () => {
    mocks.pathname = '/dashboard/espacos/e2';
    renderSidebar();
    const headerSidebar = document.querySelector('[data-slot="sidebar-header"]') as HTMLElement;
    const footerSidebar = document.querySelector('[data-slot="sidebar-footer"]') as HTMLElement;
    expect(within(headerSidebar).getByText('Thalyson Wilker')).toBeInTheDocument();
    expect(
      within(footerSidebar).getByRole('link', { name: 'Voltar ao Início' })
    ).toBeInTheDocument();

    const navEspaco = screen.getByRole('list', { name: 'Navegação do Espaço' });
    const visaoGeral = within(navEspaco).getByRole('link', { name: 'Visão geral' });
    expect(visaoGeral).toHaveAttribute('href', '/dashboard/espacos/e2');
    expect(visaoGeral).toHaveAttribute('aria-current', 'page');
    expect(screen.queryByRole('list', { name: 'Espaços' })).not.toBeInTheDocument();
  });

  it('o menu do usuário no topo tem só "Minha conta" e "Sair"', async () => {
    mocks.pathname = '/dashboard/espacos/e1';
    renderSidebar();
    const headerSidebar = document.querySelector('[data-slot="sidebar-header"]') as HTMLElement;
    fireEvent.click(within(headerSidebar).getByText('Thalyson Wilker'));
    const itens = await screen.findAllByRole('menuitem');
    expect(itens.map((i) => i.textContent)).toEqual(['Minha conta', 'Sair']);
  });

  it('"Minha conta" leva a /dashboard/profile (0039 AC-3)', async () => {
    mocks.pathname = '/dashboard/espacos/e1';
    renderSidebar();
    const headerSidebar = document.querySelector('[data-slot="sidebar-header"]') as HTMLElement;
    fireEvent.click(within(headerSidebar).getByText('Thalyson Wilker'));
    fireEvent.click(await screen.findByRole('menuitem', { name: 'Minha conta' }));
    expect(mocks.push).toHaveBeenCalledWith('/dashboard/profile');
  });
});

describe('0039 AC-3: Minha conta', () => {
  it('a página se chama "Minha conta | NEO"', () => {
    expect(contaMetadata.title).toBe('Minha conta | NEO');
  });
});

function renderHeaderComSidebar() {
  return render(
    <SidebarProvider defaultOpen>
      <Header comSidebar />
    </SidebarProvider>
  );
}

const normalizarIds = (html: string) => html.replace(/id="base-ui-[^"]+"/g, 'id="base-ui"');

describe('0039 AC-4 e 0041 AC-2: cabeçalho enxuto nos dois modos', () => {
  it('no modo global, mostra marca NEO, trilha "Início" e menu do usuário sem toggle de sidebar', async () => {
    render(<Header comSidebar={false} />);
    const header = screen.getByRole('banner');
    expect(within(header).getByRole('link', { name: 'NEO — Início' })).toHaveAttribute(
      'href',
      '/dashboard/overview'
    );
    expect(within(header).getByText('Início')).toBeInTheDocument();
    expect(
      within(header).queryByRole('button', { name: 'Recolher ou abrir o menu' })
    ).not.toBeInTheDocument();
    expect(within(header).getAllByRole('button')).toHaveLength(1);

    fireEvent.click(within(header).getByRole('button', { name: 'Menu do usuário' }));
    const itens = await screen.findAllByRole('menuitem');
    expect(itens.map((i) => i.textContent)).toEqual(['Minha conta', 'Sair']);
    fireEvent.click(itens[0]);
    expect(mocks.push).toHaveBeenCalledWith('/dashboard/profile');
  });

  it('em Minha conta, a trilha é "Minha conta" e não há toggle de sidebar', () => {
    mocks.pathname = '/dashboard/profile/security';
    render(<Header comSidebar={false} />);
    const header = screen.getByRole('banner');
    expect(within(header).getByText('Minha conta')).toBeInTheDocument();
    expect(
      within(header).queryByRole('button', { name: 'Recolher ou abrir o menu' })
    ).not.toBeInTheDocument();
  });

  it('no modo Espaço, mostra só o botão do menu e a trilha do Espaço', () => {
    mocks.pathname = '/dashboard/espacos/e1';
    renderHeaderComSidebar();
    const header = screen.getByRole('banner');
    expect(
      within(header).getByRole('button', { name: 'Recolher ou abrir o menu' })
    ).toBeInTheDocument();
    expect(within(header).getByText('Neo')).toBeInTheDocument();
    expect(header.querySelectorAll('a')).toHaveLength(0);
  });
});

describe('0041 AC-1, AC-2, AC-5, AC-6: DashboardShell condicional', () => {
  it('AC-1 e AC-6: em /dashboard/overview mantém sidebar indisponível mesmo com defaultSidebarOpen=true', () => {
    render(
      <DashboardShell defaultSidebarOpen>
        <div>conteúdo global</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(
      screen.queryByRole('button', { name: 'Recolher ou abrir o menu' })
    ).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Pular para o conteúdo' })).toHaveAttribute(
      'href',
      '#main-content'
    );
    expect(screen.getByRole('main')).toHaveTextContent('conteúdo global');
    expect(screen.getByRole('button', { name: 'Menu do usuário' })).toBeInTheDocument();
  });

  it('AC-2 e AC-6: em /dashboard/profile mantém sidebar indisponível', () => {
    mocks.pathname = '/dashboard/profile';
    render(
      <DashboardShell defaultSidebarOpen>
        <div>perfil</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(screen.getByText('Minha conta')).toBeInTheDocument();
  });

  it('AC-6: enquanto a validade/autorização está pendente, mantém sidebar indisponível', () => {
    mocks.pathname = '/dashboard/espacos/e1';
    mocks.usuario = null;
    render(
      <DashboardShell defaultSidebarOpen>
        <div>carregando</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(
      screen.queryByRole('button', { name: 'Recolher ou abrir o menu' })
    ).not.toBeInTheDocument();
  });

  it('AC-6: Espaço inexistente e de terceiro têm tratamento idêntico sem sidebar nem dados alheios', () => {
    mocks.pathname = '/dashboard/espacos/nao-existe';
    const { container: c1, unmount } = render(
      <DashboardShell defaultSidebarOpen>
        <div>não encontrado</div>
      </DashboardShell>
    );
    expect(c1.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(within(screen.getByRole('banner')).getByText('Espaço')).toBeInTheDocument();
    expect(screen.queryByText('Faculdade')).not.toBeInTheDocument();
    const htmlInexistente = normalizarIds(c1.innerHTML);
    unmount();

    mocks.pathname = '/dashboard/espacos/de-outro-usuario';
    const { container: c2 } = render(
      <DashboardShell defaultSidebarOpen>
        <div>não encontrado</div>
      </DashboardShell>
    );
    expect(c2.querySelector('[data-slot="sidebar"]')).toBeNull();
    expect(normalizarIds(c2.innerHTML)).toBe(htmlInexistente);
  });

  it('AC-4 e AC-6: em Espaço válido, disponibiliza sidebar e separa estado expandido/recolhido e mobile', () => {
    mocks.pathname = '/dashboard/espacos/e1';
    const { rerender } = render(
      <DashboardShell defaultSidebarOpen>
        <div>espaco</div>
      </DashboardShell>
    );
    const sidebar = document.querySelector('[data-slot="sidebar"]');
    expect(sidebar).not.toBeNull();
    expect(sidebar).toHaveAttribute('data-state', 'expanded');
    const toggle = screen.getByRole('button', { name: 'Recolher ou abrir o menu' });
    expect(toggle).toHaveAttribute('aria-expanded', 'true');

    fireEvent.click(toggle);
    expect(document.querySelector('[data-slot="sidebar"]')).toHaveAttribute(
      'data-state',
      'collapsed'
    );
    expect(toggle).toHaveAttribute('aria-expanded', 'false');

    // Novo mount em mobile: inicia fechada sem reservar espaço e abre em drawer no clique.
    window.matchMedia = vi.fn().mockReturnValue({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn()
    });
    rerender(
      <DashboardShell key='mobile' defaultSidebarOpen>
        <div>espaco mobile</div>
      </DashboardShell>
    );
    const toggleMobile = screen.getByRole('button', { name: 'Recolher ou abrir o menu' });
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(toggleMobile);
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'true');
  });

  it('AC-5 e AC-7: retornar ao Início oculta a sidebar, trocar de Espaço atualiza contexto e mobile fecha ao navegar', () => {
    mocks.pathname = '/dashboard/espacos/e1';
    const { rerender } = render(
      <DashboardShell defaultSidebarOpen>
        <div>conteudo</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="espaco-contexto"]')).toHaveTextContent('Neo');

    // Troca direta de Espaço: mantém sidebar e atualiza contexto para e2.
    mocks.pathname = '/dashboard/espacos/e2';
    rerender(
      <DashboardShell defaultSidebarOpen>
        <div>conteudo</div>
      </DashboardShell>
    );
    const contextoE2 = document.querySelector('[data-slot="espaco-contexto"]') as HTMLElement;
    expect(contextoE2).toHaveAttribute('data-tipo', 'estudos');
    expect(within(contextoE2).getByText('Faculdade')).toHaveStyle({ color: '#38BDF8' });
    expect(screen.getByRole('link', { name: 'Visão geral' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/e2'
    );

    // Retorno ao dashboard global: sidebar volta a ficar indisponível.
    mocks.pathname = '/dashboard/overview';
    rerender(
      <DashboardShell defaultSidebarOpen>
        <div>conteudo</div>
      </DashboardShell>
    );
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();

    // Mobile: clicar em "Voltar ao Início" dentro do drawer fecha o menu mobile.
    window.matchMedia = vi.fn().mockReturnValue({
      matches: true,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn()
    });
    mocks.pathname = '/dashboard/espacos/e1';
    rerender(
      <DashboardShell key='mobile-nav' defaultSidebarOpen>
        <div>conteudo</div>
      </DashboardShell>
    );
    const toggleMobile = screen.getByRole('button', { name: 'Recolher ou abrir o menu' });
    fireEvent.click(toggleMobile);
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'true');
    fireEvent.click(screen.getByRole('link', { name: 'Voltar ao Início' }));
    expect(toggleMobile).toHaveAttribute('aria-expanded', 'false');
  });
});

describe('0039 AC-5: tema único NEO escuro e identidade Neo', () => {
  it('o layout raiz fixa o tema NEO escuro, sem seletor nem cookie de tema', () => {
    const layout = readFileSync(src('app/layout.tsx'), 'utf8');
    expect(layout).toMatch(/data-theme='neo'/);
    expect(layout).toMatch(/className='dark'/);
    expect(layout).toMatch(/forcedTheme='dark'/);
    expect(layout).not.toMatch(/active_theme/);
    expect(existsSync(src('components/themes/theme-selector.tsx'))).toBe(false);
    expect(existsSync(src('components/themes/theme-mode-toggle.tsx'))).toBe(false);
  });

  it('só o tema NEO é carregado', () => {
    const css = readFileSync(src('styles/theme.css'), 'utf8');
    expect(css.match(/@import/g)).toHaveLength(1);
    expect(css).toMatch(/themes\/neo\.css/);
  });

  it('os metadados seguem o padrão "<página> | NEO" e não citam o template', () => {
    expect(rootMetadata.title).toEqual({ default: 'NEO', template: '%s' });
    expect(homeMetadata.title).toBe('Início | NEO');
    const textos = [rootMetadata.description, rootMetadata.applicationName].join(' ');
    expect(textos).not.toMatch(/shadcn|dashboard|kiranism/i);
    expect(rootMetadata.openGraph).toBeUndefined();
    expect(rootMetadata.twitter).toBeUndefined();
  });
});
