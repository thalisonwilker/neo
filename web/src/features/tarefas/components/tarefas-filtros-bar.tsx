'use client';

import * as React from 'react';
import { IconSearch, IconX } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ROTULO_PRIORIDADE_TAREFA, ROTULO_STATUS_TAREFA } from '../tarefa-rules';
import type { PrioridadeTarefa, ProjetoElegivelDTO, StatusTarefa } from '../types';

export interface FiltrosTarefasValores {
  busca: string;
  projetoId: string;
  status: string;
  prioridade: string;
}

interface TarefasFiltrosBarProps {
  filtros: FiltrosTarefasValores;
  projetosElegiveis: ProjetoElegivelDTO[];
  exibirFiltroProjeto?: boolean;
  aoMudar: (novos: Partial<FiltrosTarefasValores>) => void;
  aoLimpar: () => void;
  carregando?: boolean;
}

export function TarefasFiltrosBar({
  filtros,
  projetosElegiveis,
  exibirFiltroProjeto = true,
  aoMudar,
  aoLimpar,
  carregando
}: TarefasFiltrosBarProps) {
  const possuiFiltrosAtivos =
    filtros.busca.trim() !== '' ||
    filtros.projetoId !== 'todos' ||
    filtros.status !== 'todos' ||
    filtros.prioridade !== 'todos';

  return (
    <div
      className='flex flex-col gap-3 rounded-xl border border-border/60 bg-card/40 p-3 sm:flex-row sm:items-center sm:flex-wrap'
      data-testid='filtros-tarefas'
    >
      {/* Busca */}
      <div className='relative flex-1 min-w-[200px]'>
        <IconSearch className='absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground' />
        <Input
          placeholder='Buscar tarefas por título ou descrição...'
          value={filtros.busca}
          onChange={(e) => aoMudar({ busca: e.target.value })}
          disabled={carregando}
          className='pl-9 h-9 text-xs'
        />
      </div>

      {/* Filtro por Projeto */}
      {exibirFiltroProjeto && (
        <div className='w-full sm:w-auto min-w-[160px]'>
          <select
            value={filtros.projetoId}
            onChange={(e) => aoMudar({ projetoId: e.target.value })}
            disabled={carregando}
            aria-label='Filtrar por projeto'
            className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50'
          >
            <option value='todos'>Todos os Projetos</option>
            {projetosElegiveis.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}
              </option>
            ))}
          </select>
        </div>
      )}

      {/* Filtro por Status */}
      <div className='w-full sm:w-auto min-w-[140px]'>
        <select
          value={filtros.status}
          onChange={(e) => aoMudar({ status: e.target.value })}
          disabled={carregando}
          aria-label='Filtrar por status'
          className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50'
        >
          <option value='todos'>Todos os Status</option>
          {(Object.keys(ROTULO_STATUS_TAREFA) as StatusTarefa[]).map((s) => (
            <option key={s} value={s}>
              {ROTULO_STATUS_TAREFA[s]}
            </option>
          ))}
        </select>
      </div>

      {/* Filtro por Prioridade */}
      <div className='w-full sm:w-auto min-w-[130px]'>
        <select
          value={filtros.prioridade}
          onChange={(e) => aoMudar({ prioridade: e.target.value })}
          disabled={carregando}
          aria-label='Filtrar por prioridade'
          className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50'
        >
          <option value='todos'>Todas Prioridades</option>
          {(Object.keys(ROTULO_PRIORIDADE_TAREFA) as PrioridadeTarefa[]).map((p) => (
            <option key={p} value={p}>
              {ROTULO_PRIORIDADE_TAREFA[p]}
            </option>
          ))}
        </select>
      </div>

      {/* Botão Limpar Filtros */}
      {possuiFiltrosAtivos && (
        <Button
          variant='ghost'
          size='sm'
          onClick={aoLimpar}
          disabled={carregando}
          className='h-9 px-2 text-xs gap-1 text-muted-foreground hover:text-foreground'
        >
          <IconX className='size-3.5' />
          <span>Limpar</span>
        </Button>
      )}
    </div>
  );
}
