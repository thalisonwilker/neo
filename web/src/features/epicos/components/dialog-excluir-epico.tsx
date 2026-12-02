import React, { useState } from 'react';
import { IconAlertTriangle, IconLoader2 } from '@tabler/icons-react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle
} from '@/components/ui/alert-dialog';
import type { EpicoDTO } from '../types';

interface DialogExcluirEpicoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  epico: EpicoDTO | null;
  onConfirmar: (epicoId: string) => Promise<boolean>;
}

export function DialogExcluirEpico({
  aberto,
  onOpenChange,
  epico,
  onConfirmar
}: DialogExcluirEpicoProps) {
  const [excluindo, setExcluindo] = useState(false);

  if (!epico) return null;

  const handleExcluir = async (e: React.MouseEvent) => {
    e.preventDefault();
    setExcluindo(true);
    const sucesso = await onConfirmar(epico.id);
    setExcluindo(false);
    if (sucesso) {
      onOpenChange(false);
    }
  };

  return (
    <AlertDialog open={aberto} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle className='flex items-center gap-2 text-destructive'>
            <IconAlertTriangle className='h-5 w-5' />
            Excluir Épico
          </AlertDialogTitle>
          <AlertDialogDescription className='space-y-2'>
            <span>
              Tem certeza que deseja excluir o épico{' '}
              <strong className='text-foreground'>"{epico.titulo}"</strong>?
            </span>
            <span className='block text-xs bg-muted/60 p-2.5 rounded-md border border-border/60 text-muted-foreground'>
              <strong className='text-foreground'>Desvinculação segura:</strong> As{' '}
              <span className='font-semibold text-foreground'>{epico.total_tarefas} tarefas</span>{' '}
              associadas a este épico <u>não serão excluídas</u>. O vínculo com este épico será
              apenas removido com segurança.
            </span>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={excluindo}>Cancelar</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleExcluir}
            disabled={excluindo}
            className='bg-destructive hover:bg-destructive/90 text-destructive-foreground'
          >
            {excluindo && <IconLoader2 className='h-4 w-4 mr-2 animate-spin' />}
            Confirmar Exclusão
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}
