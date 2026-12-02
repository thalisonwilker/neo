import { render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/espacos/t1/projetos',
  push: vi.fn(),
  replace: vi.fn(),
  getToken: vi.fn(),
  protect: vi.fn(),
  usuario: null as UsuarioDTO | null
}));

vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: mocks.getToken }),
  useClerk: () => ({ signOut: vi.fn() }),
  useUser: () => ({
    user: { fullName: 'Thalyson', imageUrl: '', emailAddresses: [{ emailAddress: 'd@neo.app' }] }
  })
}));

vi.mock('@clerk/nextjs/server', () => ({
  auth: {
    protect: mocks.protect
  }
}));

vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: mocks.push, replace: mocks.replace })
}));

vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => (mocks.usuario ? { usuario: mocks.usuario, recarregar: vi.fn() } : null)
}));

import { TodosOsProjetosView } from '@/features/projetos/components/projeto-lista-view';
import ProjetosEspacoPage from './page';

const espacoTrabalho: EspacoDTO = {
  id: 't1',
  nome: 'Neo Trabalho',
  tipo: 'trabalho',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false,
  projetos_ativos: 1
};

const espacoEstudos: EspacoDTO = {
  id: 'e1',
  nome: 'Estudos',
  tipo: 'estudos',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 15,
  agentes_sugeridos: false,
  projetos_ativos: 0
};

const usuarioAutenticado: UsuarioDTO = {
  id: 'u1',
  email: 'd@neo.app',
  nome_exibicao: 'Thalyson',
  primeiro_acesso_concluido: true,
  espacos: [espacoTrabalho, espacoEstudos]
};

describe('0045 AC-1, AC-8: Página /dashboard/espacos/[id]/projetos', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.getToken.mockResolvedValue('token-jwt-mock');
    mocks.protect.mockResolvedValue({});
    mocks.usuario = usuarioAutenticado;
  });

  it('AC-1: renderiza listagem para Espaço do tipo trabalho pertencente ao usuário', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      lista: {
        total_geral: 0,
        total_filtrado: 0,
        total_ativos: 0,
        pagina: 1,
        tamanho_pagina: 20,
        total_paginas: 1,
        projetos: []
      }
    });

    render(<TodosOsProjetosView espacoId='t1' fetchFn={fetchMock} />);

    await waitFor(() => {
      expect(
        screen.getByRole('heading', { level: 1, name: 'Todos os Projetos' })
      ).toBeInTheDocument();
    });
    expect(screen.getByRole('link', { name: /Novo Projeto/i })).toBeInTheDocument();
  });

  it('AC-1: exibe tela neutra de 404 quando o Espaço não existe ou pertence a terceiros', () => {
    render(<TodosOsProjetosView espacoId='espaco-inexistente' />);

    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();
    expect(
      screen.getByText('Este Espaço não existe ou não pertence à sua conta.')
    ).toBeInTheDocument();
  });

  it('AC-1: exibe aviso quando o Espaço não é do tipo trabalho', () => {
    render(<TodosOsProjetosView espacoId='e1' />);

    expect(
      screen.getByText('Projetos disponíveis apenas em Espaços de Trabalho e Pessoal')
    ).toBeInTheDocument();
  });

  it('AC-1: componente de página server protege rota com auth.protect e resolve params', async () => {
    const pageJsx = await ProjetosEspacoPage({
      params: Promise.resolve({ id: 't1' })
    });
    expect(mocks.protect).toHaveBeenCalled();
    expect(pageJsx).toBeDefined();
  });
});
