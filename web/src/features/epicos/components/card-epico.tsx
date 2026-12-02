import React from 'react';
import Link from 'next/link';
import {
  IconCalendar,
  IconCheck,
  IconChevronRight,
  IconDotsVertical,
  IconEdit,
  IconFolder,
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
import type { EpicoDTO, StatusEpico } from '../types';

interface CardEpicoProps {
  epico: EpicoDTO;
  espacoId: string;
  onEditar: (epico: EpicoDTO) => void;
  onExcluir: (epico: EpicoDTO) => void;
  onAlterarStatus: (epicoId: string, novoStatus: StatusEpico) => void;
}

const mapStatusEpico: Record<
  StatusEpico,
  { label: string; variant: 'outline' | 'secondary' | 'default' | 'destructive' }
> = {
  planejamento: { label: 'Planejamento', variant: 'outline' },
  em_andamento: { label: 'Em andamento', variant: 'secondary' },
  concluido: { label: 'Concluído', variant: 'default' },
  cancelado: { label: 'Cancelado', variant: 'destructive' }
};

export function CardEpico({
  epico,
  espacoId,
  onEditar,
  onExcluir,
  onAlterarStatus
}: CardEpicoProps) {
  const isConcluido = epico.status === 'concluido';
  const dataInicioFormatada = epico.data_inicio
    ? new Date(epico.data_inicio + 'T00:00:00').toLocaleDateString('pt-BR')
    : null;
  const dataAlvoFormatada = epico.data_alvo
    ? new Date(epico.data_alvo + 'T00:00:00').toLocaleDateString('pt-BR')
    : null;

  return (
    <div
      className='p-4 rounded-xl border border-border/70 bg-card hover:border-primary/40 transition-all flex flex-col justify-between space-y-4'
      data-testid={`card-epico-${epico.id}`}
    >
      <div className='space-y-2'>
        {/* Topo do card: Projeto e Ações */}
        <div className='flex items-center justify-between gap-2'>
          {epico.nome_projeto ? (
            <Link
              href={`/dashboard/espacos/${espacoId}/projetos/${epico.projeto_id}`}
              className='text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-1 font-medium'
            >
              <IconFolder className='h-3.5 w-3.5' />
              {epico.nome_projeto}
            </Link>
          ) : (
            <span className='text-xs text-muted-foreground'>Projeto</span>
          )}

          <div className='flex items-center gap-1'>
            <Badge
              variant={mapStatusEpico[epico.status]?.variant ?? 'outline'}
              className='text-xs capitalize'
            >
              {mapStatusEpico[epico.status]?.label ?? epico.status}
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
                    <span className='sr-only'>Ações do épico</span>
                  </Button>
                }
              />
              <DropdownMenuContent align='end'>
                <DropdownMenuItem onClick={() => onEditar(epico)}>
                  <IconEdit className='h-3.5 w-3.5 mr-2' />
                  Editar épico
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                {epico.status !== 'em_andamento' && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(epico.id, 'em_andamento')}>
                    <IconRefresh className='h-3.5 w-3.5 mr-2' />
                    Mover para Em andamento
                  </DropdownMenuItem>
                )}
                {epico.status !== 'concluido' && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(epico.id, 'concluido')}>
                    <IconCheck className='h-3.5 w-3.5 mr-2' />
                    Marcar como Concluído
                  </DropdownMenuItem>
                )}
                {epico.status !== 'cancelado' && (
                  <DropdownMenuItem onClick={() => onAlterarStatus(epico.id, 'cancelado')}>
                    <IconX className='h-3.5 w-3.5 mr-2' />
                    Cancelar épico
                  </DropdownMenuItem>
                )}
                <DropdownMenuSeparator />
                <DropdownMenuItem
                  onClick={() => onExcluir(epico)}
                  className='text-destructive focus:text-destructive'
                >
                  <IconTrash className='h-3.5 w-3.5 mr-2' />
                  Excluir épico
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>

        {/* Título e Descrição */}
        <div>
          <h3
            className={`font-semibold text-base ${
              isConcluido ? 'line-through text-muted-foreground' : 'text-foreground'
            }`}
          >
            {epico.titulo}
          </h3>
          {epico.descricao && (
            <p className='text-xs text-muted-foreground line-clamp-2 mt-1'>{epico.descricao}</p>
          )}
        </div>

        {/* Datas limites */}
        {(dataInicioFormatada || dataAlvoFormatada) && (
          <div className='flex items-center gap-2 text-xs text-muted-foreground pt-1'>
            <IconCalendar className='h-3.5 w-3.5 shrink-0' />
            <span>
              {dataInicioFormatada && dataAlvoFormatada
                ? `${dataInicioFormatada} até ${dataAlvoFormatada}`
                : dataAlvoFormatada
                  ? `Meta: ${dataAlvoFormatada}`
                  : `Início: ${dataInicioFormatada}`}
            </span>
          </div>
        )}
      </div>

      {/* Barra de Progresso ponderado */}
      <div className='space-y-1.5 pt-2 border-t border-border/40'>
        <div className='flex items-center justify-between text-xs'>
          <span className='text-muted-foreground'>Progresso</span>
          <span className='font-semibold text-foreground'>
            {(epico.percentual_conclusao ?? 0).toFixed(0)}%
          </span>
        </div>
        <div className='w-full h-2 rounded-full bg-muted overflow-hidden'>
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              isConcluido
                ? 'bg-emerald-600'
                : (epico.percentual_conclusao ?? 0) > 0
                  ? 'bg-primary'
                  : 'bg-muted-foreground/30'
            }`}
            style={{ width: `${Math.min(100, Math.max(0, epico.percentual_conclusao))}%` }}
          />
        </div>
        <div className='flex items-center justify-between text-[11px] text-muted-foreground'>
          <span>
            {epico.tarefas_concluidas} de {epico.total_tarefas} tarefas concluídas
          </span>
          <Link
            href={`/dashboard/espacos/${espacoId}/tarefas?projeto_id=${epico.projeto_id}`}
            className='hover:text-primary transition-colors flex items-center gap-0.5'
          >
            Ver tarefas
            <IconChevronRight className='h-3 w-3' />
          </Link>
        </div>
      </div>
    </div>
  );
}
