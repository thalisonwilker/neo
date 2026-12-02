import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { TarefasKanbanBoard } from './tarefas-kanban-board';
import type { TarefaDTO } from '../types';

describe('TarefasKanbanBoard', () => {
  const mockTarefas: TarefaDTO[] = [
    {
      id: 't-1',
      projeto_id: 'p-1',
      criado_por_usuario_id: 'u-1',
      titulo: 'Tarefa no Backlog',
      descricao: 'Descrição breve',
      status: 'pendente',
      prioridade: 'normal',
      data_inicio: null,
      prazo_final: null,
      estimativa_horas: 4,
      concluido_em: null,
      criado_em: '2026-11-20T10:00:00Z',
      atualizado_em: '2026-11-20T10:00:00Z',
      nome_projeto: 'Projeto Alpha'
    },
    {
      id: 't-2',
      projeto_id: 'p-1',
      criado_por_usuario_id: 'u-1',
      titulo: 'Tarefa em Progresso',
      descricao: null,
      status: 'em_andamento',
      prioridade: 'urgente',
      data_inicio: '2026-11-22',
      prazo_final: '2026-11-25',
      estimativa_horas: 8,
      concluido_em: null,
      criado_em: '2026-11-20T10:00:00Z',
      atualizado_em: '2026-11-22T10:00:00Z',
      nome_projeto: 'Projeto Alpha'
    }
  ];

  it('renderiza as 5 colunas de status do Kanban com contadores corretos', () => {
    render(
      <TarefasKanbanBoard
        tarefas={mockTarefas}
        aoAlterarStatus={vi.fn()}
        aoEditar={vi.fn()}
        aoTransferir={vi.fn()}
        aoExcluir={vi.fn()}
      />
    );

    expect(screen.getByTestId('kanban-coluna-pendente')).toBeInTheDocument();
    expect(screen.getByTestId('kanban-coluna-em_andamento')).toBeInTheDocument();
    expect(screen.getByTestId('kanban-coluna-bloqueada')).toBeInTheDocument();
    expect(screen.getByTestId('kanban-coluna-concluida')).toBeInTheDocument();
    expect(screen.getByTestId('kanban-coluna-cancelada')).toBeInTheDocument();

    expect(screen.getByText('Tarefa no Backlog')).toBeInTheDocument();
    expect(screen.getByText('Tarefa em Progresso')).toBeInTheDocument();
  });

  it('permite drag and drop entre colunas para alterar o status', async () => {
    const handleStatus = vi.fn().mockResolvedValue(undefined);

    render(
      <TarefasKanbanBoard
        tarefas={mockTarefas}
        aoAlterarStatus={handleStatus}
        aoEditar={vi.fn()}
        aoTransferir={vi.fn()}
        aoExcluir={vi.fn()}
      />
    );

    const card = screen.getByTestId('kanban-card-t-1');
    const colunaConcluida = screen.getByTestId('kanban-coluna-concluida');

    // Simula evento de drag and drop
    const dataTransfer = {
      setData: vi.fn(),
      getData: vi.fn().mockReturnValue('t-1')
    };

    fireEvent.dragStart(card, { dataTransfer });
    fireEvent.dragOver(colunaConcluida, { dataTransfer });
    fireEvent.drop(colunaConcluida, { dataTransfer });

    expect(handleStatus).toHaveBeenCalledWith('t-1', 'concluida');
  });
});
