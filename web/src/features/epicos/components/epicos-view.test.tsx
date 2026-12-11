import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { EpicosView } from './epicos-view';
import type { EpicoDTO } from '../types';

const mocks = vi.hoisted(() => ({
  listar: vi.fn(),
  criar: vi.fn(),
  editar: vi.fn(),
  status: vi.fn(),
  excluir: vi.fn(),
  projetos: vi.fn()
}));

vi.mock('@/features/auth/session', () => ({
  useAuth: () => ({ getToken: async () => 'mock-token' })
}));

vi.mock('../api', () => ({
  listarEpicos: mocks.listar,
  criarEpico: mocks.criar,
  editarEpico: mocks.editar,
  alterarStatusEpico: mocks.status,
  excluirEpico: mocks.excluir
}));

vi.mock('@/features/tarefas/api', () => ({
  fetchProjetosElegiveis: mocks.projetos
}));

const mockEpico: EpicoDTO = {
  id: 'ep-1',
  projeto_id: 'proj-1',
  titulo: 'Modernização do Checkout',
  descricao: 'Refatoração da arquitetura do checkout.',
  status: 'em_andamento',
  data_inicio: '2026-01-01',
  data_alvo: '2026-06-30',
  percentual_conclusao: 50.0,
  total_tarefas: 4,
  tarefas_concluidas: 2,
  criado_em: '2026-01-01T00:00:00Z',
  atualizado_em: '2026-01-01T00:00:00Z',
  nome_projeto: 'E-commerce Core'
};

describe('EpicosView', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.listar.mockResolvedValue({ ok: true, data: [mockEpico] });
    mocks.projetos.mockResolvedValue({
      ok: true,
      data: [{ id: 'proj-1', nome: 'E-commerce Core' }]
    });
    mocks.status.mockResolvedValue({
      ok: true,
      data: { ...mockEpico, status: 'concluido' }
    });
    mocks.criar.mockResolvedValue({
      ok: true,
      data: { ...mockEpico, id: 'ep-2', titulo: 'Novo Épico' }
    });
  });

  it('renderiza lista de épicos com métricas de progresso', async () => {
    render(<EpicosView espacoId='espaco-1' />);

    expect(await screen.findByText('Modernização do Checkout')).toBeInTheDocument();
    expect(screen.getByText('Refatoração da arquitetura do checkout.')).toBeInTheDocument();
    expect(screen.getByText('E-commerce Core')).toBeInTheDocument();
    expect(screen.getByText('50%')).toBeInTheDocument();
    expect(screen.getByText(/2 de 4 tarefas concluídas/i)).toBeInTheDocument();
  });

  it('permite abrir modal de criação de épico e enviar formulário', async () => {
    render(<EpicosView espacoId='espaco-1' />);

    const botaoNovo = await screen.findByRole('button', { name: /novo épico/i });
    fireEvent.click(botaoNovo);

    expect(await screen.findByText(/crie uma iniciativa macro que agrupa/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/título do épico/i), {
      target: { value: 'Iniciativa Cloud' }
    });
    fireEvent.change(screen.getByLabelText(/descrição/i), {
      target: { value: 'Migração para AWS' }
    });

    const botaoSalvar = screen.getByRole('button', { name: /criar épico/i });
    fireEvent.click(botaoSalvar);

    await waitFor(() => {
      expect(mocks.criar).toHaveBeenCalledWith(
        'mock-token',
        'espaco-1',
        expect.objectContaining({
          titulo: 'Iniciativa Cloud',
          projeto_id: 'proj-1'
        })
      );
    });
  });
});
