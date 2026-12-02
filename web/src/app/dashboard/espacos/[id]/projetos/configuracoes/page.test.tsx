import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  protect: vi.fn(),
  getToken: vi.fn().mockResolvedValue('fake-token'),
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

vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => (mocks.usuario ? { usuario: mocks.usuario, recarregar: vi.fn() } : null)
}));

import ConfiguracoesProjetosPage from './page';

const espacoTrabalho: EspacoDTO = {
  id: 't1',
  nome: 'Neo Trabalho',
  tipo: 'trabalho',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false,
  projetos_ativos: 1
};

const espacoPessoal: EspacoDTO = {
  id: 'p1',
  nome: 'Pessoal',
  tipo: 'hobbies',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 10,
  agentes_sugeridos: false,
  projetos_ativos: 0
};

describe('0046 AC-1: ConfiguracoesProjetosPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('exige autenticacao via auth.protect()', async () => {
    mocks.usuario = {
      id: 'u1',
      nome_exibicao: 'Thalyson',
      email: 'dev@neo.com',
      primeiro_acesso_concluido: true,
      espacos: [espacoTrabalho]
    };

    const element = await ConfiguracoesProjetosPage({
      params: Promise.resolve({ id: 't1' })
    });
    render(element);

    expect(mocks.protect).toHaveBeenCalled();
  });

  it('trata espaco nao encontrado de forma neutra', async () => {
    mocks.usuario = {
      id: 'u1',
      nome_exibicao: 'Thalyson',
      email: 'dev@neo.com',
      primeiro_acesso_concluido: true,
      espacos: [espacoTrabalho]
    };

    const element = await ConfiguracoesProjetosPage({
      params: Promise.resolve({ id: 'inexistente' })
    });
    render(element);

    expect(screen.getByText(/Espaço não encontrado/i)).toBeInTheDocument();
  });

  it('bloqueia espaco que nao seja do tipo trabalho', async () => {
    mocks.usuario = {
      id: 'u1',
      nome_exibicao: 'Thalyson',
      email: 'dev@neo.com',
      primeiro_acesso_concluido: true,
      espacos: [espacoPessoal]
    };

    const element = await ConfiguracoesProjetosPage({
      params: Promise.resolve({ id: 'p1' })
    });
    render(element);

    expect(
      screen.getByText(/Projetos disponíveis apenas em Espaços de Trabalho/i)
    ).toBeInTheDocument();
  });
});
