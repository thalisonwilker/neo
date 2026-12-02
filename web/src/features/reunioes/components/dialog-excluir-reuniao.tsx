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
import type { ReuniaoDTO } from '../types';

interface DialogExcluirReuniaoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  reuniao: ReuniaoDTO | null;
  onConfirmar: (reuniaoId: string) => Promise<boolean>;
}

export function DialogExcluirReuniao({
  aberto,
  onOpenChange,
  reuniao,
  onConfirmar
}: DialogExcluirReuniaoProps) {
  const [excluindo, setExcluindo] = useState(false);

  if (!reuniao) return null;

  const handleExcluir = async (e: React.MouseEvent) => {
    e.preventDefault();
    setExcluindo(true);
    const sucesso = await onConfirmar(reuniao.id);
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
            Excluir Reunião
          </AlertDialogTitle>
          <AlertDialogDescription>
            Tem certeza que deseja excluir permanentemente a reunião{' '}
            <strong className='text-foreground'>"{reuniao.titulo}"</strong>? Esta ação não pode ser
            desfeita.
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
