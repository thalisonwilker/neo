import React from 'react';
import Link from 'next/link';
import {
  IconCheck,
  IconDotsVertical,
  IconEdit,
  IconExternalLink,
  IconFolder,
  IconHome,
  IconRefresh,
  IconTrash,
  IconX
} from '@tabler/icons-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu';
import type { ReuniaoDTO, StatusReuniao } from '../types';

interface CardReuniaoProps {
  reuniao: ReuniaoDTO;
  espacoId: string;
  onEditar: (reuniao: ReuniaoDTO) => void;
  onExcluir: (reuniao: ReuniaoDTO) => void;
  onAlterarStatus: (reuniaoId: string, novoStatus: StatusReuniao) => void;
}

const mapStatusReuniao: Record<
  StatusReuniao,
  { label: string; variant: 'outline' | 'default' | 'destructive' }
> = {
  agendada: { label: 'Agendada', variant: 'outline' },
  realizada: { label: 'Realizada', variant: 'default' },
  cancelada: { label: 'Cancelada', variant: 'destructive' }
};

export function CardReuniao({
  reuniao,
  espacoId,
  onEditar,
  onExcluir,
  onAlterarStatus
}: CardReuniaoProps) {
  const isAgendada = reuniao.status === 'agendada';
  const isRealizada = reuniao.status === 'realizada';

  const dInicio = new Date(reuniao.data_inicio);
  const dFim = new Date(reuniao.data_fim);

  const dataFormatada = dInicio.toLocaleDateString('pt-BR', {
    weekday: 'short',
    day: '2-digit',
    month: 'short'
  });

  const horaInicio = dInicio.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  const horaFim = dFim.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });

  return (
    <div
      className='p-4 rounded-xl border border-border/70 bg-card hover:border-primary/40 transition-all flex flex-col justify-between space-y-3'
      data-testid={`card-reuniao-${reuniao.id}`}
    >
      <div className='space-y-2'>
        {/* Cabeçalho do Card: Horário, Projeto e Status */}
        <div className='flex items-center justify-between gap-2 flex-wrap'>
          <div className='flex items-center gap-2'>
            <span className='font-semibold text-xs text-primary bg-primary/10 px-2 py-0.5 rounded capitalize'>
              {dataFormatada}
            </span>
            <span className='text-xs text-muted-foreground font-mono'>
              {horaInicio} - {horaFim}
            </span>
          </div>

          <div className='flex items-center gap-1.5'>
            <Badge
              variant={mapStatusReuniao[reuniao.status]?.variant ?? 'outline'}
              className='text-xs capitalize'
            >
              {mapStatusReuniao[reuniao.status]?.label ?? reuniao.status}
            </Badge>

            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <Button
                    variant='ghost'
                    size='sm'
                    className='h-7 w-7 p-0 text-muted-foreground hover:text-foreground'
                  >
                    <IconDotsVertical className='h-4 w-4' />
                    <span className='sr-only'>Ações da reunião</span>
                  </Button>
                }
              />
              <DropdownMenuContent align='end'>
                <DropdownMenuItem onClick={() => onEditar(reuniao)}>
                  <IconEdit className='h-3.5 w-3.5 mr-2' />
                  Editar reunião
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {!isRealizada && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(reuniao.id, 'realizada')}>
                    <IconCheck className='h-3.5 w-3.5 mr-2' />
                    Marcar como Realizada
                  </DropdownMenuItem>
                )}
                {reuniao.status !== 'agendada' && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(reuniao.id, 'agendada')}>
                    <IconRefresh className='h-3.5 w-3.5 mr-2' />
                    Reabrir reunião
                  </DropdownMenuItem>
                )}
                {reuniao.status !== 'cancelada' && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(reuniao.id, 'cancelada')}>
                    <IconX className='h-3.5 w-3.5 mr-2' />
                    Cancelar reunião
                  </DropdownMenuItem>
                )}
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => onExcluir(reuniao)}
                  className='text-destructive focus:text-destructive'
                >
                  <IconTrash className='h-3.5 w-3.5 mr-2' />
                  Excluir reunião
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>

        {/* Título e Projeto */}
        <div>
          <h3
            className={`font-semibold text-base ${isRealizada ? 'text-muted-foreground' : 'text-foreground'}`}
          >
            {reuniao.titulo}
          </h3>

          <div className='flex items-center gap-2 mt-1'>
            {reuniao.nome_projeto ? (
              <Link
                href={`/dashboard/espacos/${espacoId}/projetos/${reuniao.projeto_id}`}
                className='text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-1 font-medium'
              >
                <IconFolder className='h-3 w-3' />
                {reuniao.nome_projeto}
              </Link>
            ) : (
              <span className='text-xs text-muted-foreground flex items-center gap-1'>
                <IconHome className='h-3 w-3' />
                Geral do Espaço
              </span>
            )}
          </div>
        </div>

        {/* Pauta */}
        {reuniao.pauta && (
          <p className='text-xs text-muted-foreground line-clamp-2 bg-muted/30 p-2 rounded-md border border-border/40'>
            {reuniao.pauta}
          </p>
        )}
      </div>

      {/* Ações inferiores */}
      <div className='flex items-center justify-between pt-2 border-t border-border/40 gap-2 flex-wrap'>
        {reuniao.link_url ? (
          <a
            href={reuniao.link_url}
            target='_blank'
            rel='noopener noreferrer'
            className='inline-flex items-center gap-1.5 text-xs h-8 px-3 rounded-md font-medium border border-primary/30 text-primary hover:bg-primary/10 transition-colors'
          >
            <IconExternalLink className='h-3.5 w-3.5' />
            Acessar chamada
          </a>
        ) : (
          <span className='text-xs text-muted-foreground italic'>Sem link de chamada</span>
        )}

        {isAgendada && (
          <Button
            size='sm'
            variant='ghost'
            aria-label='Marcar como realizada'
            onClick={() => onAlterarStatus(reuniao.id, 'realizada')}
            className='text-xs gap-1 h-8 text-emerald-600 hover:text-emerald-700 hover:bg-emerald-50 dark:hover:bg-emerald-950/30'
          >
            <IconCheck className='h-3.5 w-3.5' />
            Marcar Realizada
          </Button>
        )}
      </div>
    </div>
  );
}
