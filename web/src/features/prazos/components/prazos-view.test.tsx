import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PrazosView } from './prazos-view';
import type { PrazosConsolidadosDTO } from '../types';

const mocks = vi.hoisted(() => ({
  obterPrazos: vi.fn(),
  projetos: vi.fn(),
  alterarStatus: vi.fn()
}));

vi.mock('@/features/auth/session', () => ({
  useAuth: () => ({ getToken: async () => 'mock-token' })
}));

vi.mock('../api', () => ({
  obterPrazosConsolidados: mocks.obterPrazos
}));

vi.mock('@/features/tarefas/api', () => ({
  fetchProjetosElegiveis: mocks.projetos,
  alterarStatusTarefa: mocks.alterarStatus
}));

const mockDadosPrazos: PrazosConsolidadosDTO = {
  total_com_prazo: 3,
  total_atrasadas: 1,
  total_hoje: 1,
  total_semana: 1,
  atrasadas: [
    {
      id: 't-1',
      projeto_id: 'p-1',
      criado_por_usuario_id: 'user-1',
      titulo: 'Tarefa Atrasada',
      descricao: null,
      prioridade: 'alta',
      status: 'em_andamento',
      data_inicio: null,
      prazo_final: '2026-01-01',
      estimativa_horas: null,
      concluido_em: null,
      criado_em: '2026-01-01T00:00:00Z',
      atualizado_em: '2026-01-01T00:00:00Z',
      nome_projeto: 'Projeto Alpha',
      epico_id: null,
      nome_epico: null
    }
  ],
  vencem_hoje: [
    {
      id: 't-2',
      projeto_id: 'p-1',
      criado_por_usuario_id: 'user-1',
      titulo: 'Tarefa de Hoje',
      descricao: null,
      prioridade: 'normal',
      status: 'pendente',
      data_inicio: null,
      prazo_final: '2026-11-30',
      estimativa_horas: null,
      concluido_em: null,
      criado_em: '2026-01-01T00:00:00Z',
      atualizado_em: '2026-01-01T00:00:00Z',
      nome_projeto: 'Projeto Alpha',
      epico_id: null,
      nome_epico: null
    }
  ],
  esta_semana: [
    {
      id: 't-3',
      projeto_id: 'p-1',
      criado_por_usuario_id: 'user-1',
      titulo: 'Tarefa da Semana',
      descricao: null,
      prioridade: 'baixa',
      status: 'pendente',
      data_inicio: null,
      prazo_final: '2026-12-04',
      estimativa_horas: null,
      concluido_em: null,
      criado_em: '2026-01-01T00:00:00Z',
      atualizado_em: '2026-01-01T00:00:00Z',
      nome_projeto: 'Projeto Alpha',
      epico_id: null,
      nome_epico: null
    }
  ],
  proximos_30_dias: []
};

describe('PrazosView', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.obterPrazos.mockResolvedValue({ ok: true, data: mockDadosPrazos });
    mocks.projetos.mockResolvedValue({
      ok: true,
      data: [{ id: 'p-1', nome: 'Projeto Alpha' }]
    });
    mocks.alterarStatus.mockResolvedValue({
      ok: true,
      data: { ...mockDadosPrazos.atrasadas[0], status: 'concluida' }
    });
  });

  it('exibe indicadores consolidados e seções de prazos', async () => {
    render(<PrazosView espacoId='espaco-1' />);

    expect(await screen.findByText('Central de Prazos')).toBeInTheDocument();
    expect(screen.getByText('Tarefa Atrasada')).toBeInTheDocument();
    expect(screen.getByText('Tarefa de Hoje')).toBeInTheDocument();
    expect(screen.getByText('Tarefa da Semana')).toBeInTheDocument();

    // Indicadores
    expect(screen.getByText('Total com Prazo')).toBeInTheDocument();
    expect(screen.getAllByText('Atrasadas').length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText('Vencem Hoje').length).toBeGreaterThanOrEqual(1);
  });

  it('permite concluir tarefa rapidamente pelo card de prazo', async () => {
    render(<PrazosView espacoId='espaco-1' />);

    const botaoConcluir = await screen.findByRole('button', {
      name: /concluir tarefa tarefa atrasada/i
    });
    fireEvent.click(botaoConcluir);

    await waitFor(() => {
      expect(mocks.alterarStatus).toHaveBeenCalledWith(
        'mock-token',
        'espaco-1',
        't-1',
        'concluida'
      );
    });
  });

  it('permite filtrar por período ao clicar nos botões de filtro', async () => {
    render(<PrazosView espacoId='espaco-1' />);

    const botaoFiltroHoje = await screen.findByRole('button', { name: /hoje/i });
    fireEvent.click(botaoFiltroHoje);

    await waitFor(() => {
      expect(mocks.obterPrazos).toHaveBeenCalledWith(
        'mock-token',
        'espaco-1',
        expect.objectContaining({ periodo: 'hoje' })
      );
    });
  });
});
