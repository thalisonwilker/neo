'use client';

import * as React from 'react';
import {
  IconAlertTriangle,
  IconCheck,
  IconClock,
  IconHourglassEmpty,
  IconListDetails,
  IconPlayerPause
} from '@tabler/icons-react';
import { Card, CardContent } from '@/components/ui/card';
import type { IndicadoresTarefasDTO } from '../types';

interface IndicadoresTarefasCardsProps {
  indicadores: IndicadoresTarefasDTO;
}

export function IndicadoresTarefasCards({ indicadores }: IndicadoresTarefasCardsProps) {
  const cards = [
    {
      titulo: 'Total',
      valor: indicadores.total,
      icone: IconListDetails,
      cor: 'text-foreground',
      borda: 'border-border/60'
    },
    {
      titulo: 'Pendentes',
      valor: indicadores.pendentes,
      icone: IconHourglassEmpty,
      cor: 'text-amber-500',
      borda: 'border-amber-500/30'
    },
    {
      titulo: 'Em andamento',
      valor: indicadores.em_andamento,
      icone: IconClock,
      cor: 'text-sky-500',
      borda: 'border-sky-500/30'
    },
    {
      titulo: 'Bloqueadas',
      valor: indicadores.bloqueadas,
      icone: IconPlayerPause,
      cor: 'text-rose-500',
      borda: 'border-rose-500/30'
    },
    {
      titulo: 'Concluídas',
      valor: indicadores.concluidas,
      icone: IconCheck,
      cor: 'text-emerald-500',
      borda: 'border-emerald-500/30'
    },
    {
      titulo: 'Atrasadas',
      valor: indicadores.atrasadas,
      icone: IconAlertTriangle,
      cor: 'text-red-500',
      borda: 'border-red-500/30'
    }
  ];

  return (
    <div className='flex flex-col gap-3' data-testid='indicadores-tarefas'>
      <div className='grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6'>
        {cards.map((c) => {
          const Icone = c.icone;
          return (
            <Card
              key={c.titulo}
              className={`p-3 bg-card/60 backdrop-blur-sm transition-all hover:bg-card ${c.borda}`}
            >
              <CardContent className='p-0 flex flex-col gap-1'>
                <div className='flex items-center justify-between'>
                  <span className='text-xs font-medium text-muted-foreground'>{c.titulo}</span>
                  <Icone className={`size-4 ${c.cor}`} />
                </div>
                <span className={`text-2xl font-bold tracking-tight ${c.cor}`}>{c.valor}</span>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Barra de Progresso e Percentual de Conclusão */}
      <div className='flex items-center justify-between gap-4 rounded-lg border border-border/60 bg-card/40 p-3'>
        <div className='flex flex-col gap-1 flex-1'>
          <div className='flex items-center justify-between text-xs'>
            <span className='text-muted-foreground font-medium'>Taxa de conclusão</span>
            <span className='font-semibold text-emerald-500'>
              {indicadores.percentual_conclusao.toFixed(1)}%
            </span>
          </div>
          <div className='h-2 w-full overflow-hidden rounded-full bg-secondary/50'>
            <div
              className='h-full bg-emerald-500 transition-all duration-300 rounded-full'
              style={{
                width: `${Math.min(100, Math.max(0, indicadores.percentual_conclusao))}%`
              }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
