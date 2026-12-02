import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { TarefasTabelaCompacta } from './tarefas-tabela-compacta';
import type { TarefaDTO } from '../types';

describe('TarefasTabelaCompacta', () => {
  const mockTarefa: TarefaDTO = {
    id: 't-1',
    projeto_id: 'p-1',
    criado_por_usuario_id: 'u-1',
    titulo: 'Configurar CI/CD',
    descricao: 'Pipeline do GitHub Actions',
    status: 'pendente',
    prioridade: 'alta',
    data_inicio: '2026-11-01',
    prazo_final: '2026-11-10',
    estimativa_horas: 12,
    concluido_em: null,
    criado_em: '2026-11-01T10:00:00Z',
    atualizado_em: '2026-11-01T10:00:00Z',
    nome_projeto: 'Projeto Alpha'
  };

  it('exibe estado vazio quando não há tarefas', () => {
    render(
      <TarefasTabelaCompacta
        tarefas={[]}
        total={0}
        pagina={1}
        tamanhoPagina={20}
        paginas={1}
        aoMudarPagina={vi.fn()}
        aoAlterarStatus={vi.fn()}
        aoEditar={vi.fn()}
        aoTransferir={vi.fn()}
        aoExcluir={vi.fn()}
      />
    );

    expect(screen.getByText('Nenhuma tarefa encontrada')).toBeInTheDocument();
  });

  it('renderiza os dados da tarefa e permite alteração de status inline', async () => {
    const handleStatus = vi.fn().mockResolvedValue(undefined);

    render(
      <TarefasTabelaCompacta
        tarefas={[mockTarefa]}
        total={1}
        pagina={1}
        tamanhoPagina={20}
        paginas={1}
        aoMudarPagina={vi.fn()}
        aoAlterarStatus={handleStatus}
        aoEditar={vi.fn()}
        aoTransferir={vi.fn()}
        aoExcluir={vi.fn()}
      />
    );

    expect(screen.getByText('Configurar CI/CD')).toBeInTheDocument();
    expect(screen.getByText('Projeto Alpha')).toBeInTheDocument();
    expect(screen.getByText('Alta')).toBeInTheDocument();
    expect(screen.getByText('12.0h')).toBeInTheDocument();

    const selectStatus = screen.getByLabelText('Alterar status da tarefa Configurar CI/CD');
    expect(selectStatus).toBeInTheDocument();

    fireEvent.change(selectStatus, { target: { value: 'concluida' } });
    expect(handleStatus).toHaveBeenCalledWith('t-1', 'concluida');
  });
});
