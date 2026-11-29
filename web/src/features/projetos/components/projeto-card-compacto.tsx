'use client';

import * as React from 'react';
import Link from 'next/link';
import {
  IconCalendar,
  IconChecklist,
  IconClock,
  IconCoin,
  IconEye,
  IconSettings
} from '@tabler/icons-react';

import { Badge } from '@/components/ui/badge';
import { Button, buttonVariants } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger
} from '@/components/ui/tooltip';
import type { ProjetoDTO } from '@/lib/api';
import { cn } from '@/lib/utils';
import {
  ROTULO_CICLO_VIDA,
  ROTULO_METODOLOGIA_PROJETO,
  ROTULO_PRIORIDADE_PROJETO,
  ROTULO_STATUS_PROJETO,
  ROTULO_TIPO_PROJETO,
  VARIANTE_STATUS_PROJETO,
  formatarHorasProjeto,
  formatarPrazoFinalProjeto
} from '../projeto-rules';

export interface ProjetoCardCompactoProps {
  projeto: ProjetoDTO;
  espacoId: string;
}

const bloquearAcaoIndisponivel = (e: React.MouseEvent | React.KeyboardEvent) => {
  e.preventDefault();
  e.stopPropagation();
};

export function ProjetoCardCompacto({ projeto, espacoId }: ProjetoCardCompactoProps) {
  const urlVisaoGeral = `/dashboard/espacos/${espacoId}/projetos/${projeto.id}`;

  const onKeyDownIndisponivel = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      bloquearAcaoIndisponivel(e);
    }
  };

  return (
    <Card className='p-4 transition-colors hover:border-sidebar-ring/40'>
      <div className='flex flex-col gap-3 md:flex-row md:items-start md:justify-between'>
        {/* Identificação principal */}
        <div className='flex-1 space-y-1.5 min-w-0'>
          <div className='flex flex-wrap items-center gap-2'>
            <Link
              href={urlVisaoGeral}
              className='text-base font-semibold text-foreground hover:text-primary transition-colors truncate'
            >
              {projeto.nome}
            </Link>
            <Badge variant={VARIANTE_STATUS_PROJETO[projeto.status]}>
              {ROTULO_STATUS_PROJETO[projeto.status]}
            </Badge>
            <Badge variant='outline' className='text-muted-foreground'>
              {ROTULO_TIPO_PROJETO[projeto.tipo]}
            </Badge>
          </div>

          <div className='flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground'>
            <span>{ROTULO_METODOLOGIA_PROJETO[projeto.metodologia]}</span>
            <span>•</span>
            <span>{ROTULO_CICLO_VIDA[projeto.ciclo_vida]}</span>
            <span>•</span>
            <span>Prioridade {ROTULO_PRIORIDADE_PROJETO[projeto.prioridade]}</span>
          </div>

          {projeto.descricao && (
            <p className='text-xs text-muted-foreground line-clamp-2 pt-0.5'>
              {projeto.descricao}
            </p>
          )}
        </div>

        {/* 3 Botões de Ação Rápida */}
        <TooltipProvider delay={150}>
          <div className='flex items-center gap-1 shrink-0 self-end md:self-start pt-1 md:pt-0'>
            <Tooltip>
              <TooltipTrigger
                render={
                  <Link
                    href={urlVisaoGeral}
                    className={cn(
                      buttonVariants({ variant: 'outline', size: 'sm' }),
                      'h-8 px-2.5 gap-1.5'
                    )}
                    aria-label={`Visão geral do projeto ${projeto.nome}`}
                  >
                    <IconEye className='size-3.5' />
                    <span className='text-xs hidden sm:inline'>Visão geral</span>
                  </Link>
                }
              />
              <TooltipContent>Abrir visão geral do projeto</TooltipContent>
            </Tooltip>

            <Tooltip>
              <TooltipTrigger
                render={
                  <Button
                    variant='ghost'
                    size='sm'
                    className='h-8 px-2.5 gap-1.5 text-muted-foreground opacity-60 cursor-not-allowed hover:bg-transparent'
                    aria-disabled='true'
                    tabIndex={0}
                    aria-label='Tarefas (Em breve)'
                    onClick={bloquearAcaoIndisponivel}
                    onKeyDown={onKeyDownIndisponivel}
                  >
                    <IconChecklist className='size-3.5' />
                    <span className='text-xs hidden sm:inline'>Tarefas</span>
                  </Button>
                }
              />
              <TooltipContent>Módulo de tarefas em breve</TooltipContent>
            </Tooltip>

            <Tooltip>
              <TooltipTrigger
                render={
                  <Button
                    variant='ghost'
                    size='sm'
                    className='h-8 px-2.5 gap-1.5 text-muted-foreground opacity-60 cursor-not-allowed hover:bg-transparent'
                    aria-disabled='true'
                    tabIndex={0}
                    aria-label='Configurações do projeto (Em breve)'
                    onClick={bloquearAcaoIndisponivel}
                    onKeyDown={onKeyDownIndisponivel}
                  >
                    <IconSettings className='size-3.5' />
                    <span className='text-xs hidden sm:inline'>Configurações</span>
                  </Button>
                }
              />
              <TooltipContent>Configurações do projeto em breve</TooltipContent>
            </Tooltip>
          </div>
        </TooltipProvider>
      </div>

      {/* Indicadores operacionais, temporais e financeiros (honestos e compactos) */}
      <TooltipProvider delay={150}>
        <div className='mt-3.5 pt-3 border-t grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs'>
          {/* Operacional: Tarefas e Horas */}
          <div className='space-y-0.5'>
            <div className='text-muted-foreground flex items-center gap-1'>
              <IconChecklist className='size-3' />
              <span>Tarefas</span>
            </div>
            <Tooltip>
              <TooltipTrigger
                render={
                  <button
                    type='button'
                    className='font-medium text-foreground cursor-help underline decoration-dotted bg-transparent p-0 border-0 text-xs inline-flex'
                    aria-label='Total de tarefas indisponível: módulo de tarefas em breve'
                  >
                    —
                  </button>
                }
              />
              <TooltipContent>Módulo de tarefas disponível em breve</TooltipContent>
            </Tooltip>
          </div>

          <div className='space-y-0.5'>
            <div className='text-muted-foreground flex items-center gap-1'>
              <IconClock className='size-3' />
              <span>Horas</span>
            </div>
            <div className='font-medium text-foreground'>
              {projeto.estimativa_horas !== null
                ? formatarHorasProjeto(projeto.estimativa_horas)
                : projeto.meta_semanal_horas !== null
                  ? `${formatarHorasProjeto(projeto.meta_semanal_horas)}/sem`
                  : '—'}
            </div>
          </div>

          {/* Temporal: Prazo */}
          <div className='space-y-0.5'>
            <div className='text-muted-foreground flex items-center gap-1'>
              <IconCalendar className='size-3' />
              <span>Prazo final</span>
            </div>
            <div className='font-medium text-foreground'>
              {formatarPrazoFinalProjeto(projeto.prazo_final, projeto.ciclo_vida)}
            </div>
          </div>

          {/* Financeiro: Orçamento */}
          <div className='space-y-0.5'>
            <div className='text-muted-foreground flex items-center gap-1'>
              <IconCoin className='size-3' />
              <span>Financeiro</span>
            </div>
            <Tooltip>
              <TooltipTrigger
                render={
                  <button
                    type='button'
                    className='font-medium text-foreground cursor-help underline decoration-dotted bg-transparent p-0 border-0 text-xs inline-flex'
                    aria-label='Indicador financeiro indisponível: módulo financeiro em breve'
                  >
                    —
                  </button>
                }
              />
              <TooltipContent>Módulo financeiro disponível em breve</TooltipContent>
            </Tooltip>
          </div>
        </div>
      </TooltipProvider>
    </Card>
  );
}
