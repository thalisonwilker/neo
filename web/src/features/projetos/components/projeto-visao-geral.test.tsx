import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, ProjetoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/espacos/t1/projetos/p1',
  getToken: vi.fn(),
  fetchProjeto: vi.fn(),
  signOut: vi.fn(),
  usuario: null as UsuarioDTO | null
}));

vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: mocks.getToken }),
  useClerk: () => ({ signOut: mocks.signOut }),
  useUser: () => ({
    user: { fullName: 'Thalyson', imageUrl: '', emailAddresses: [{ emailAddress: 'd@neo.app' }] }
  })
}));
vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() })
}));
vi.mock('@/features/auth/use-sign-out', async (importOriginal) => {
  const atual = await importOriginal<typeof import('@/features/auth/use-sign-out')>();
  return {
    ...atual,
    useSignOut: () => mocks.signOut
  };
});
vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => (mocks.usuario ? { usuario: mocks.usuario, recarregar: vi.fn() } : null)
}));
vi.mock('@/lib/api', async (importOriginal) => {
  const atual = await importOriginal<typeof import('@/lib/api')>();
  return {
    ...atual,
    fetchProjeto: mocks.fetchProjeto
  };
});

import { DashboardShell } from '@/components/layout/dashboard-shell';
import { ProjetoVisaoGeralView } from './projeto-visao-geral';

const espacoTrabalho: EspacoDTO = {
  id: 't1',
  nome: 'Neo',
  tipo: 'trabalho',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false,
  projetos_ativos: 1
};

const projetoMock = (parcial: Partial<ProjetoDTO> = {}): ProjetoDTO => ({
  id: 'p1',
  espaco_id: 't1',
  criado_por_usuario_id: 'u1',
  nome: 'Neo ERP',
  descricao: null,
  objetivo: null,
  tipo: 'desenvolvimento_software',
  ciclo_vida: 'evolucao_continua',
  status: 'planejamento',
  prioridade: 'normal',
  metodologia: 'kanban',
  data_inicio: null,
  prazo_final: null,
  data_encerramento: null,
  estimativa_horas: null,
  meta_semanal_horas: null,
  criado_em: '2026-11-28T17:00:00Z',
  atualizado_em: '2026-11-28T17:00:00Z',
  configuracao: {
    projeto_id: 'p1',
    tarefas: true,
    epicos: true,
    roadmap: true,
    controle_horas: true,
    documentacao: true,
    controle_financeiro: false,
    git_deploys: false,
    agentes_skills: false,
    workflows_automacoes: false,
    criado_em: '2026-11-28T17:00:00Z',
    atualizado_em: '2026-11-28T17:00:00Z'
  },
  ...parcial
});

beforeEach(() => {
  window.matchMedia = vi.fn().mockReturnValue({
    matches: false,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn()
  });
  mocks.pathname = '/dashboard/espacos/t1/projetos/p1';
  mocks.getToken.mockResolvedValue('tok');
  mocks.fetchProjeto.mockReset();
  mocks.signOut.mockReset();
  mocks.usuario = {
    id: 'u1',
    email: 'd@neo.app',
    nome_exibicao: 'Thalyson',
    primeiro_acesso_concluido: true,
    espacos: [espacoTrabalho]
  };
});

describe('0044 AC-6 e AC-7: visão geral do Projeto e diferenciação 404', () => {
  it('AC-7: renderiza dados reais, "Sem prazo definido" sem atraso, navegação futura e sidebar contextual', async () => {
    mocks.fetchProjeto.mockResolvedValueOnce({
      ok: true,
      status: 200,
      projeto: projetoMock({
        descricao: 'Plataforma central',
        objetivo: 'Unificar entregas',
        estimativa_horas: 100,
        meta_semanal_horas: 20
      })
    });

    render(
      <DashboardShell defaultSidebarOpen>
        <ProjetoVisaoGeralView espacoId='t1' projetoId='p1' />
      </DashboardShell>
    );

    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Neo ERP' })).toBeInTheDocument()
    );
    expect(document.title).toBe('Neo ERP | NEO');
    expect(document.querySelector('[data-slot="sidebar"]')).not.toBeNull();

    expect(screen.getByText('Planejamento')).toBeInTheDocument();
    expect(screen.getByText('Sem prazo definido')).toBeInTheDocument();
    expect(screen.queryByText(/atrasad/i)).not.toBeInTheDocument();
    expect(screen.getByText('100h')).toBeInTheDocument();
    expect(screen.getByText('20h')).toBeInTheDocument();

    const navProjeto = screen.getByRole('navigation', { name: 'Navegação do Projeto' });
    expect(within(navProjeto).getByRole('link', { name: 'Visão geral' })).toHaveAttribute(
      'aria-current',
      'page'
    );
    expect(within(navProjeto).getByRole('link', { name: 'Tarefas' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/t1/tarefas?projeto_id=p1'
    );
    for (const aba of ['Épicos', 'Roadmap', 'Documentação', 'Configurações']) {
      expect(within(navProjeto).getByRole('button', { name: `${aba} (Em breve)` })).toHaveAttribute(
        'aria-disabled',
        'true'
      );
    }
  });

  it('AC-6: diferencia "Espaço não encontrado" (sem sidebar) de "Projeto não encontrado" (com sidebar)', async () => {
    mocks.pathname = '/dashboard/espacos/outro/projetos/p1';
    const { rerender } = render(
      <DashboardShell defaultSidebarOpen>
        <ProjetoVisaoGeralView espacoId='outro' projetoId='p1' />
      </DashboardShell>
    );
    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();
    expect(document.querySelector('[data-slot="sidebar"]')).toBeNull();

    mocks.pathname = '/dashboard/espacos/t1/projetos/inexistente';
    mocks.fetchProjeto.mockResolvedValueOnce({
      ok: false,
      status: 404,
      erro: { erro: 'projeto_nao_encontrado', mensagem: 'Projeto não encontrado.' }
    });
    rerender(
      <DashboardShell defaultSidebarOpen>
        <ProjetoVisaoGeralView espacoId='t1' projetoId='inexistente' />
      </DashboardShell>
    );

    await waitFor(() =>
      expect(screen.getByRole('heading', { name: 'Projeto não encontrado' })).toBeInTheDocument()
    );
    expect(document.querySelector('[data-slot="sidebar"]')).not.toBeNull();
    expect(screen.getByRole('link', { name: 'Voltar ao Espaço' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/t1'
    );
  });

  it('permite tentar novamente após erro 503 e encerra sessão em 401', async () => {
    mocks.fetchProjeto
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        erro: { erro: 'api_indisponivel', mensagem: 'API indisponível.' }
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        projeto: projetoMock({
          ciclo_vida: 'prazo_definido',
          data_inicio: '2026-12-01',
          prazo_final: '2026-12-31'
        })
      });

    render(<ProjetoVisaoGeralView espacoId='t1' projetoId='p1' />);
    await waitFor(() =>
      expect(screen.getByText('Não foi possível carregar o Projeto')).toBeInTheDocument()
    );
    fireEvent.click(screen.getByRole('button', { name: 'Tentar novamente' }));
    await waitFor(() => expect(screen.getByText('31/12/2026')).toBeInTheDocument());

    mocks.fetchProjeto.mockResolvedValueOnce({
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida.' }
    });
    render(<ProjetoVisaoGeralView espacoId='t1' projetoId='p2' />);
    await waitFor(() => expect(mocks.signOut).toHaveBeenCalledTimes(1));
  });
});
