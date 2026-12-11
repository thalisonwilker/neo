import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
const mocks = vi.hoisted(() => ({ listarEpicos: vi.fn() }));
vi.mock('@/features/auth/session', () => ({ useAuth: () => ({ getToken: async () => 'token' }) }));
vi.mock('@/features/epicos/api', () => ({ listarEpicos: mocks.listarEpicos }));
import { ModalNovaTarefa } from './modal-nova-tarefa';
import type { ProjetoElegivelDTO } from '../types';

describe('ModalNovaTarefa', () => {
  const mockProjetos: ProjetoElegivelDTO[] = [
    { id: 'p-1', nome: 'Projeto Alpha', status: 'em_andamento', recurso_tarefas_habilitado: true },
    { id: 'p-2', nome: 'Projeto Beta', status: 'planejamento', recurso_tarefas_habilitado: true }
  ];

  beforeEach(() => {
    mocks.listarEpicos.mockResolvedValue({ ok: true, data: [] });
  });

  it('exibe aviso educativo quando não há projetos elegíveis', () => {
    render(
      <ModalNovaTarefa
        aberto={true}
        espacoId='e-1'
        projetosElegiveis={[]}
        aoFechar={vi.fn()}
        aoCriar={vi.fn()}
      />
    );

    expect(screen.getByText('Nenhum projeto elegível encontrado')).toBeInTheDocument();
  });

  it('permite preenchimento e submissão com projeto selecionado', async () => {
    const handleCriar = vi.fn().mockResolvedValue(true);
    const handleFechar = vi.fn();

    render(
      <ModalNovaTarefa
        aberto={true}
        espacoId='e-1'
        projetosElegiveis={mockProjetos}
        aoFechar={handleFechar}
        aoCriar={handleCriar}
      />
    );

    expect(screen.getByText('Nova Tarefa')).toBeInTheDocument();

    const inputTitulo = screen.getByLabelText(/Título \*/);
    fireEvent.change(inputTitulo, { target: { value: 'Minha Nova Tarefa' } });

    const btnSubmit = screen.getByRole('button', { name: 'Criar Tarefa' });
    fireEvent.click(btnSubmit);

    expect(handleCriar).toHaveBeenCalledWith(
      expect.objectContaining({
        projeto_id: 'p-1',
        titulo: 'Minha Nova Tarefa'
      }),
      expect.any(String)
    );
  });

  it('AC-10: exibe apenas épicos do projeto selecionado e envia o vínculo opcional', async () => {
    mocks.listarEpicos.mockResolvedValue({
      ok: true,
      data: [{ id: 'ep-1', titulo: 'Épico Alpha' }]
    });
    const handleCriar = vi.fn().mockResolvedValue(true);
    render(
      <ModalNovaTarefa
        aberto={true}
        espacoId='e-1'
        projetosElegiveis={mockProjetos}
        projetoIdInicial='p-1'
        aoFechar={vi.fn()}
        aoCriar={handleCriar}
      />
    );

    await screen.findByRole('option', { name: 'Épico Alpha' });
    fireEvent.change(screen.getByLabelText(/Épico/), { target: { value: 'ep-1' } });
    fireEvent.change(screen.getByLabelText(/Título \*/), { target: { value: 'Tarefa vinculada' } });
    fireEvent.click(screen.getByRole('button', { name: 'Criar Tarefa' }));

    expect(mocks.listarEpicos).toHaveBeenCalledWith('token', 'e-1', { projetoId: 'p-1' });
    expect(handleCriar).toHaveBeenCalledWith(
      expect.objectContaining({ projeto_id: 'p-1', epico_id: 'ep-1', titulo: 'Tarefa vinculada' }),
      expect.any(String)
    );
  });
});
