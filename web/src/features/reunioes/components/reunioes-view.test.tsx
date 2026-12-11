import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ReunioesView } from './reunioes-view';

const mocks = vi.hoisted(() => ({
  listar: vi.fn(),
  criar: vi.fn(),
  status: vi.fn(),
  projetos: vi.fn()
}));

vi.mock('@/features/auth/session', () => ({ useAuth: () => ({ getToken: async () => 'token' }) }));
vi.mock('../api', () => ({
  listarReunioes: mocks.listar,
  criarReuniao: mocks.criar,
  alterarStatusReuniao: mocks.status
}));
vi.mock('@/features/tarefas/api', () => ({ fetchProjetosElegiveis: mocks.projetos }));

const reuniao = {
  id: 'r1',
  espaco_id: 'e1',
  projeto_id: null,
  titulo: 'Revisão semanal',
  data_inicio: '2099-01-01T15:00:00Z',
  data_fim: '2099-01-01T16:00:00Z',
  link_url: 'https://meet.example.com/revisao',
  pauta: null,
  status: 'agendada' as const,
  nome_projeto: null
};

describe('ReunioesView', () => {
  beforeEach(() => {
    mocks.listar.mockResolvedValue({ ok: true, data: [reuniao] });
    mocks.projetos.mockResolvedValue({ ok: true, data: [] });
    mocks.status.mockResolvedValue({ ok: true, data: { ...reuniao, status: 'realizada' } });
  });

  it('AC-9: oferece chamada em nova aba protegida e marca como realizada com um clique', async () => {
    render(<ReunioesView espacoId='e1' />);
    const chamada = await screen.findByRole('link', { name: /acessar chamada/i });
    expect(chamada).toHaveAttribute('target', '_blank');
    expect(chamada).toHaveAttribute('rel', 'noopener noreferrer');
    fireEvent.click(screen.getByRole('button', { name: /marcar como realizada/i }));
    await waitFor(() =>
      expect(mocks.status).toHaveBeenCalledWith('token', 'e1', 'r1', 'realizada')
    );
  });

  it('AC-7: permite agendar reunião com link e projeto opcionais', async () => {
    mocks.criar.mockResolvedValue({ ok: true, data: reuniao });
    render(<ReunioesView espacoId='e1' />);
    fireEvent.click(await screen.findByRole('button', { name: /nova reunião/i }));
    fireEvent.change(screen.getByLabelText('Título'), { target: { value: 'Planejamento' } });
    fireEvent.change(screen.getByLabelText('Início'), { target: { value: '2099-01-01T15:00' } });
    fireEvent.change(screen.getByLabelText('Fim'), { target: { value: '2099-01-01T16:00' } });
    fireEvent.change(screen.getByLabelText(/link de videochamada/i), {
      target: { value: 'https://meet.example.com/planejamento' }
    });
    fireEvent.click(screen.getByRole('button', { name: /agendar reunião/i }));
    await waitFor(() =>
      expect(mocks.criar).toHaveBeenCalledWith(
        'token',
        'e1',
        expect.objectContaining({
          titulo: 'Planejamento',
          link_url: 'https://meet.example.com/planejamento',
          projeto_id: null
        })
      )
    );
  });
});
