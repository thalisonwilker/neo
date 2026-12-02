import React from 'react';
import Link from 'next/link';
import { IconCalendar, IconCheck, IconClock, IconFolder, IconStack2 } from '@tabler/icons-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import type { StatusTarefa, TarefaDTO } from '@/features/tarefas/types';

interface CardTarefaPrazoProps {
  tarefa: TarefaDTO;
  espacoId: string;
  onConcluirRapido?: (tarefaId: string) => void;
  onAlterarStatus?: (tarefaId: string, novoStatus: StatusTarefa) => void;
}

const mapPrioridade: Record<
  string,
  { label: string; variant: 'outline' | 'secondary' | 'destructive' }
> = {
  baixa: { label: 'Baixa', variant: 'outline' },
  normal: { label: 'Normal', variant: 'secondary' },
  alta: { label: 'Alta', variant: 'destructive' },
  urgente: { label: 'Urgente', variant: 'destructive' }
};

const mapStatus: Record<StatusTarefa, { label: string }> = {
  pendente: { label: 'Pendente' },
  em_andamento: { label: 'Em andamento' },
  bloqueada: { label: 'Bloqueada' },
  concluida: { label: 'Concluída' },
  cancelada: { label: 'Cancelada' }
};

export function CardTarefaPrazo({
  tarefa,
  espacoId,
  onConcluirRapido,
  onAlterarStatus
}: CardTarefaPrazoProps) {
  const isConcluida = tarefa.status === 'concluida';
  const isCancelada = tarefa.status === 'cancelada';
  const isAtrasada = !!tarefa.atrasada && !isConcluida && !isCancelada;

  const dataFormatada = tarefa.prazo_final
    ? new Date(tarefa.prazo_final + 'T00:00:00').toLocaleDateString('pt-BR')
    : 'Sem prazo';

  return (
    <div
      className={`flex flex-col sm:flex-row items-start sm:items-center justify-between p-3.5 rounded-lg border transition-all ${
        isConcluida
          ? 'bg-muted/30 border-border/40 opacity-75'
          : isAtrasada
            ? 'bg-destructive/5 border-destructive/30 hover:border-destructive/60'
            : 'bg-card border-border/70 hover:border-primary/40'
      }`}
      data-testid={`card-tarefa-prazo-${tarefa.id}`}
    >
      <div className='flex items-start sm:items-center gap-3 min-w-0 flex-1'>
        <Button
          variant={isConcluida ? 'default' : 'outline'}
          size='sm'
          className={`h-7 w-7 rounded-full p-0 shrink-0 ${
            isConcluida ? 'bg-emerald-600 hover:bg-emerald-700 text-white' : ''
          }`}
          onClick={() => {
            if (isConcluida) {
              onAlterarStatus?.(tarefa.id, 'em_andamento');
            } else if (onConcluirRapido) {
              onConcluirRapido(tarefa.id);
            } else {
              onAlterarStatus?.(tarefa.id, 'concluida');
            }
          }}
          title={isConcluida ? 'Reabrir tarefa' : 'Marcar como concluída'}
          aria-label={
            isConcluida ? `Reabrir tarefa ${tarefa.titulo}` : `Concluir tarefa ${tarefa.titulo}`
          }
        >
          <IconCheck className='h-3.5 w-3.5' />
        </Button>

        <div className='min-w-0 flex-1'>
          <div className='flex items-center gap-2 flex-wrap'>
            <span
              className={`font-medium text-sm truncate ${
                isConcluida ? 'line-through text-muted-foreground' : 'text-foreground'
              }`}
            >
              {tarefa.titulo}
            </span>

            {isAtrasada && (
              <Badge
                variant='destructive'
                className='text-[10px] h-4 px-1.5 py-0 font-bold uppercase'
              >
                Atrasada
              </Badge>
            )}

            {tarefa.nome_projeto && (
              <Link
                href={`/dashboard/espacos/${espacoId}/projetos/${tarefa.projeto_id}`}
                className='text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-1'
              >
                <IconFolder className='h-3 w-3' />
                {tarefa.nome_projeto}
              </Link>
            )}

            {tarefa.nome_epico && (
              <Badge
                variant='outline'
                className='text-[10px] h-4 px-1.5 py-0 border-primary/30 text-primary'
              >
                <IconStack2 className='h-2.5 w-2.5 mr-1' />
                {tarefa.nome_epico}
              </Badge>
            )}
          </div>

          <div className='flex items-center gap-2 mt-1 text-xs text-muted-foreground flex-wrap'>
            <span className='flex items-center gap-1 font-mono'>
              <IconCalendar className='h-3 w-3' />
              {dataFormatada}
            </span>

            {tarefa.estimativa_horas && (
              <span className='flex items-center gap-1'>
                <IconClock className='h-3 w-3' />
                {tarefa.estimativa_horas}h
              </span>
            )}
          </div>
        </div>
      </div>

      <div className='flex items-center gap-2 mt-2 sm:mt-0 self-end sm:self-center shrink-0'>
        <Badge
          variant={mapPrioridade[tarefa.prioridade]?.variant ?? 'secondary'}
          className='text-xs capitalize'
        >
          {mapPrioridade[tarefa.prioridade]?.label ?? tarefa.prioridade}
        </Badge>

        <Badge variant='outline' className='text-xs capitalize'>
          {mapStatus[tarefa.status]?.label ?? tarefa.status}
        </Badge>
      </div>
    </div>
  );
}
