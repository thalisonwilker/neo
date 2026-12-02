import React from 'react';
import { IconAlertTriangle, IconCalendar, IconChecks, IconClock } from '@tabler/icons-react';
import { Card, CardContent } from '@/components/ui/card';
import type { PrazosConsolidadosDTO } from '../types';

interface IndicadoresPrazosProps {
  dados: PrazosConsolidadosDTO;
}

export function IndicadoresPrazos({ dados }: IndicadoresPrazosProps) {
  return (
    <div
      className='grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4'
      data-testid='indicadores-prazos'
    >
      <Card className='border-border/60 bg-card/60 backdrop-blur-sm'>
        <CardContent className='p-4 flex items-center justify-between'>
          <div>
            <p className='text-xs font-medium text-muted-foreground uppercase tracking-wider'>
              Total com Prazo
            </p>
            <h3 className='text-2xl font-bold mt-1 text-foreground'>{dados.total_com_prazo}</h3>
          </div>
          <div className='h-10 w-10 rounded-lg bg-primary/10 flex items-center justify-center text-primary'>
            <IconClock className='h-5 w-5' />
          </div>
        </CardContent>
      </Card>

      <Card className='border-destructive/30 bg-destructive/5 backdrop-blur-sm'>
        <CardContent className='p-4 flex items-center justify-between'>
          <div>
            <p className='text-xs font-medium text-destructive uppercase tracking-wider'>
              Atrasadas
            </p>
            <h3 className='text-2xl font-bold mt-1 text-destructive'>{dados.total_atrasadas}</h3>
          </div>
          <div className='h-10 w-10 rounded-lg bg-destructive/10 flex items-center justify-center text-destructive'>
            <IconAlertTriangle className='h-5 w-5' />
          </div>
        </CardContent>
      </Card>

      <Card className='border-amber-500/30 bg-amber-500/5 backdrop-blur-sm'>
        <CardContent className='p-4 flex items-center justify-between'>
          <div>
            <p className='text-xs font-medium text-amber-600 dark:text-amber-400 uppercase tracking-wider'>
              Vencem Hoje
            </p>
            <h3 className='text-2xl font-bold mt-1 text-amber-600 dark:text-amber-400'>
              {dados.total_hoje}
            </h3>
          </div>
          <div className='h-10 w-10 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-600 dark:text-amber-400'>
            <IconCalendar className='h-5 w-5' />
          </div>
        </CardContent>
      </Card>

      <Card className='border-blue-500/30 bg-blue-500/5 backdrop-blur-sm'>
        <CardContent className='p-4 flex items-center justify-between'>
          <div>
            <p className='text-xs font-medium text-blue-600 dark:text-blue-400 uppercase tracking-wider'>
              Esta Semana
            </p>
            <h3 className='text-2xl font-bold mt-1 text-blue-600 dark:text-blue-400'>
              {dados.total_semana}
            </h3>
          </div>
          <div className='h-10 w-10 rounded-lg bg-blue-500/10 flex items-center justify-center text-blue-600 dark:text-blue-400'>
            <IconChecks className='h-5 w-5' />
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
