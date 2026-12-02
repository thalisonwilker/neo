import { describe, expect, it } from 'vitest';
import {
  formatarDataTarefa,
  formatarHorasTarefa,
  isTarefaAtrasada,
  ROTULO_PRIORIDADE_TAREFA,
  ROTULO_STATUS_TAREFA
} from './tarefa-rules';

describe('tarefa-rules', () => {
  it('formata datas no padrão DD/MM/AAAA', () => {
    expect(formatarDataTarefa('2026-11-30')).toBe('30/11/2026');
    expect(formatarDataTarefa('2026-11-30T14:00:00Z')).toBe('30/11/2026');
    expect(formatarDataTarefa(null)).toBe('—');
    expect(formatarDataTarefa(undefined)).toBe('—');
  });

  it('formata estimativa de horas com sufixo h', () => {
    expect(formatarHorasTarefa(10.5)).toBe('10.5h');
    expect(formatarHorasTarefa(0)).toBe('0.0h');
    expect(formatarHorasTarefa(null)).toBe('—');
  });

  it('calcula atraso de tarefas corretamente', () => {
    // Prazo no passado com status pendente -> atrasada
    expect(isTarefaAtrasada('2020-01-01', 'pendente')).toBe(true);
    // Prazo no passado com status concluida ou cancelada -> NAO atrasada
    expect(isTarefaAtrasada('2020-01-01', 'concluida')).toBe(false);
    expect(isTarefaAtrasada('2020-01-01', 'cancelada')).toBe(false);
    // Sem prazo -> nunca atrasada
    expect(isTarefaAtrasada(null, 'pendente')).toBe(false);
    // Prazo futuro -> NAO atrasada
    expect(isTarefaAtrasada('2099-12-31', 'pendente')).toBe(false);
  });

  it('possui rótulos para todos os status e prioridades', () => {
    expect(ROTULO_STATUS_TAREFA.pendente).toBe('Pendente');
    expect(ROTULO_STATUS_TAREFA.concluida).toBe('Concluída');
    expect(ROTULO_PRIORIDADE_TAREFA.urgente).toBe('Urgente');
  });
});
