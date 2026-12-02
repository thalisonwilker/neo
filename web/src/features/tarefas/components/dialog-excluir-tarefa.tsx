'use client';

import * as React from 'react';
import { IconAlertTriangle } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog';
import type { TarefaDTO } from '../types';

interface DialogExcluirTarefaProps {
  tarefa: TarefaDTO | null;
  aoFechar: () => void;
  aoConfirmarExcluir: (tarefaId: string) => Promise<boolean>;
}

export function DialogExcluirTarefa({
  tarefa,
  aoFechar,
  aoConfirmarExcluir
}: DialogExcluirTarefaProps) {
  const [salvando, setSalvando] = React.useState(false);

  if (!tarefa) return null;

  const handleConfirmar = async () => {
    setSalvando(true);
    const ok = await aoConfirmarExcluir(tarefa.id);
    setSalvando(false);
    if (ok) {
      aoFechar();
    }
  };

  return (
    <Dialog open={Boolean(tarefa)} onOpenChange={(open) => !open && aoFechar()}>
      <DialogContent className='max-w-md'>
        <DialogHeader>
          <DialogTitle className='flex items-center gap-2 text-destructive'>
            <IconAlertTriangle className='size-5' />
            <span>Excluir Tarefa</span>
          </DialogTitle>
          <DialogDescription>
            Tem certeza de que deseja excluir a tarefa{' '}
            <strong className='text-foreground'>&ldquo;{tarefa.titulo}&rdquo;</strong>? Esta ação é
            irreversível e removerá permanentemente a tarefa do projeto{' '}
            <strong>{tarefa.nome_projeto || 'vinculado'}</strong>.
          </DialogDescription>
        </DialogHeader>

        <DialogFooter className='pt-2'>
          <Button type='button' variant='outline' size='sm' onClick={aoFechar} disabled={salvando}>
            Cancelar
          </Button>
          <Button
            type='button'
            variant='destructive'
            size='sm'
            onClick={handleConfirmar}
            disabled={salvando}
          >
            {salvando ? 'Excluindo...' : 'Sim, Excluir'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
