'use client';

import * as React from 'react';
import { IconArrowDown, IconArrowUp, IconFilterOff, IconSearch, IconX } from '@tabler/icons-react';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select';
import type { CampoOrdenacaoProjeto, DirecaoOrdenacao } from '@/lib/api';
import { OPCOES_FILTRO_STATUS, OPCOES_ORDENACAO_PROJETO, TIPOS_DE_PROJETO } from '../projeto-rules';

export interface FiltrosProjetoValores {
  busca: string;
  status: string; // 'todos' | StatusProjeto
  tipo: string; // 'todos' | TipoProjeto
  ordenarPor: CampoOrdenacaoProjeto;
  ordem: DirecaoOrdenacao;
}

export interface ProjetoFiltrosProps {
  filtros: FiltrosProjetoValores;
  aoMudar: (novosFiltros: FiltrosProjetoValores) => void;
  aoLimpar: () => void;
  carregando?: boolean;
}

export function ProjetoFiltros({ filtros, aoMudar, aoLimpar, carregando }: ProjetoFiltrosProps) {
  const temFiltrosAtivos =
    filtros.busca.trim().length > 0 ||
    filtros.status !== 'todos' ||
    filtros.tipo !== 'todos' ||
    filtros.ordenarPor !== 'atualizado_em' ||
    filtros.ordem !== 'desc';

  const atualizar = (parcial: Partial<FiltrosProjetoValores>) => {
    aoMudar({
      ...filtros,
      ...parcial
    });
  };

  const alternarDirecao = () => {
    atualizar({ ordem: filtros.ordem === 'asc' ? 'desc' : 'asc' });
  };

  return (
    <div className='flex flex-col gap-3 rounded-xl border bg-card/60 p-3.5 shadow-2xs'>
      {/* Linha 1: Campo de busca com ícone e limpeza rápida */}
      <div className='relative w-full'>
        <IconSearch className='absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground pointer-events-none' />
        <Input
          type='search'
          placeholder='Pesquisar projetos por nome...'
          value={filtros.busca}
          onChange={(e) => atualizar({ busca: e.target.value })}
          disabled={carregando}
          className='pl-9 pr-9 h-9 text-sm'
          aria-label='Pesquisar projetos por nome'
        />
        {filtros.busca && (
          <button
            type='button'
            onClick={() => atualizar({ busca: '' })}
            className='absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground p-0.5 rounded'
            aria-label='Limpar termo pesquisado'
          >
            <IconX className='size-3.5' />
          </button>
        )}
      </div>

      {/* Linha 2: Dropdowns de filtro, ordenação e reset */}
      <div className='flex flex-wrap items-center gap-2 text-xs'>
        {/* Filtro Status */}
        <div className='flex items-center gap-1.5'>
          <span className='text-muted-foreground hidden sm:inline'>Status:</span>
          <NativeSelect
            value={filtros.status}
            onChange={(e) => atualizar({ status: e.target.value })}
            disabled={carregando}
            aria-label='Filtrar por status'
            className='w-36'
          >
            {OPCOES_FILTRO_STATUS.map((op) => (
              <NativeSelectOption key={op.valor} value={op.valor}>
                {op.rotulo}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </div>

        {/* Filtro Tipo */}
        <div className='flex items-center gap-1.5'>
          <span className='text-muted-foreground hidden sm:inline'>Tipo:</span>
          <NativeSelect
            value={filtros.tipo}
            onChange={(e) => atualizar({ tipo: e.target.value })}
            disabled={carregando}
            aria-label='Filtrar por tipo'
            className='w-44'
          >
            <NativeSelectOption value='todos'>Todos os tipos</NativeSelectOption>
            {TIPOS_DE_PROJETO.map((t) => (
              <NativeSelectOption key={t.valor} value={t.valor}>
                {t.rotulo}
              </NativeSelectOption>
            ))}
          </NativeSelect>
        </div>

        {/* Ordenar por */}
        <div className='flex items-center gap-1.5 ml-auto sm:ml-0'>
          <span className='text-muted-foreground hidden sm:inline'>Ordenar:</span>
          <NativeSelect
            value={filtros.ordenarPor}
            onChange={(e) => atualizar({ ordenarPor: e.target.value as CampoOrdenacaoProjeto })}
            disabled={carregando}
            aria-label='Ordenar por'
            className='w-40'
          >
            {OPCOES_ORDENACAO_PROJETO.map((op) => (
              <NativeSelectOption key={op.valor} value={op.valor}>
                {op.rotulo}
              </NativeSelectOption>
            ))}
          </NativeSelect>

          <Button
            type='button'
            variant='outline'
            size='sm'
            onClick={alternarDirecao}
            disabled={carregando}
            className='h-8 w-8 p-0 shrink-0'
            aria-label={
              filtros.ordem === 'asc'
                ? 'Ordenação ascendente (clique para alternar para descendente)'
                : 'Ordenação descendente (clique para alternar para ascendente)'
            }
            title={
              filtros.ordem === 'asc'
                ? 'Ascendente (A-Z ou mais antigo)'
                : 'Descendente (Z-A ou mais recente)'
            }
          >
            {filtros.ordem === 'asc' ? (
              <IconArrowUp className='size-3.5' />
            ) : (
              <IconArrowDown className='size-3.5' />
            )}
          </Button>
        </div>

        {/* Botão Limpar Filtros quando ativo */}
        {temFiltrosAtivos && (
          <Button
            type='button'
            variant='ghost'
            size='sm'
            onClick={aoLimpar}
            disabled={carregando}
            className='h-8 px-2 gap-1 text-xs text-muted-foreground hover:text-foreground ml-auto'
          >
            <IconFilterOff className='size-3.5' />
            <span>Limpar filtros</span>
          </Button>
        )}
      </div>
    </div>
  );
}
