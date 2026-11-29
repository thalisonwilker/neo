'use client';

import Link from 'next/link';
import {
  IconFilterOff,
  IconFolderPlus,
  IconPlus,
  IconSearchOff
} from '@tabler/icons-react';

import { Button, buttonVariants } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { cn } from '@/lib/utils';

export interface ProjetoEmptyStateProps {
  modo: 'sem_projetos' | 'sem_resultados';
  espacoId?: string;
  aoLimparFiltros?: () => void;
}

export function ProjetoEmptyState({
  modo,
  espacoId,
  aoLimparFiltros
}: ProjetoEmptyStateProps) {
  if (modo === 'sem_resultados') {
    return (
      <Card className='flex flex-col items-center justify-center p-8 text-center border-dashed'>
        <div className='flex size-12 items-center justify-center rounded-full bg-muted text-muted-foreground mb-3'>
          <IconSearchOff className='size-6' />
        </div>
        <h3 className='text-base font-semibold text-foreground'>
          Nenhum resultado encontrado
        </h3>
        <p className='text-xs text-muted-foreground mt-1 max-w-sm'>
          Nenhum projeto corresponde aos filtros ou ao termo de busca informado.
        </p>
        {aoLimparFiltros && (
          <Button
            variant='outline'
            size='sm'
            onClick={aoLimparFiltros}
            className='mt-4 gap-1.5'
          >
            <IconFilterOff className='size-3.5' />
            <span>Limpar filtros</span>
          </Button>
        )}
      </Card>
    );
  }

  return (
    <Card className='flex flex-col items-center justify-center p-8 text-center border-dashed'>
      <div className='flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary mb-3'>
        <IconFolderPlus className='size-6' />
      </div>
      <h3 className='text-base font-semibold text-foreground'>
        Nenhum projeto cadastrado
      </h3>
      <p className='text-xs text-muted-foreground mt-1 max-w-sm'>
        Seu Espaço Trabalho ainda não possui nenhum projeto. Crie o primeiro para
        iniciar a gestão profissional e operacional.
      </p>
      {espacoId && (
        <Link
          href={`/dashboard/espacos/${espacoId}/projetos/novo`}
          className={cn(buttonVariants({ size: 'sm' }), 'mt-4 gap-1.5')}
        >
          <IconPlus className='size-3.5' />
          <span>Criar primeiro Projeto</span>
        </Link>
      )}
    </Card>
  );
}
