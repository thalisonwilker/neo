import React from 'react';
import { Progress } from '@/components/ui/progress';

interface BarraProgressoEpicoProps {
  percentual: number;
  totalTarefas: number;
  tarefasConcluidas: number;
}

export function BarraProgressoEpico({
  percentual,
  totalTarefas,
  tarefasConcluidas
}: BarraProgressoEpicoProps) {
  const percentualFormatado = Number.isInteger(percentual)
    ? `${percentual}%`
    : `${percentual.toFixed(1)}%`;

  return (
    <div className='space-y-1.5' data-testid='barra-progresso-epico'>
      <div className='flex items-center justify-between text-xs text-muted-foreground'>
        <span>
          Progresso:{' '}
          <strong className='text-foreground font-semibold'>{percentualFormatado}</strong>
        </span>
        <span>
          {tarefasConcluidas} de {totalTarefas} {totalTarefas === 1 ? 'tarefa' : 'tarefas'}
        </span>
      </div>
      <Progress value={percentual} className='h-2 w-full' />
    </div>
  );
}
