import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { IndicadoresTarefasCards } from './indicadores-tarefas-cards';
import type { IndicadoresTarefasDTO } from '../types';

describe('IndicadoresTarefasCards', () => {
  const mockIndicadores: IndicadoresTarefasDTO = {
    total: 20,
    pendentes: 4,
    em_andamento: 3,
    bloqueadas: 1,
    concluidas: 2,
    canceladas: 0,
    atrasadas: 5,
    percentual_conclusao: 10.0
  };

  it('renderiza os contadores corretamente', () => {
    render(<IndicadoresTarefasCards indicadores={mockIndicadores} />);

    expect(screen.getByText('Total')).toBeInTheDocument();
    expect(screen.getByText('20')).toBeInTheDocument();
    expect(screen.getByText('Pendentes')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText('Em andamento')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText('Bloqueadas')).toBeInTheDocument();
    expect(screen.getByText('1')).toBeInTheDocument();
    expect(screen.getByText('Concluídas')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
    expect(screen.getByText('Atrasadas')).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByText('10.0%')).toBeInTheDocument();
  });
});
