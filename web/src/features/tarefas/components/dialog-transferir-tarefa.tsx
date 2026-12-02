'use client';

import * as React from 'react';
import { IconAlertCircle, IconArrowsExchange } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import type { ProjetoElegivelDTO, TarefaDTO } from '../types';

interface DialogTransferirTarefaProps {
  tarefa: TarefaDTO | null;
  projetosElegiveis: ProjetoElegivelDTO[];
  aoFechar: () => void;
  aoTransferir: (tarefaId: string, novoProjetoId: string) => Promise<boolean>;
}

interface FormTransferirTarefaProps {
  tarefa: TarefaDTO;
  projetosDestino: ProjetoElegivelDTO[];
  aoFechar: () => void;
  aoTransferir: (tarefaId: string, novoProjetoId: string) => Promise<boolean>;
}

function FormTransferirTarefa({
  tarefa,
  projetosDestino,
  aoFechar,
  aoTransferir
}: FormTransferirTarefaProps) {
  const [novoProjetoId, setNovoProjetoId] = React.useState(() => projetosDestino[0]?.id || '');
  const [erro, setErro] = React.useState<string | null>(null);
  const [salvando, setSalvando] = React.useState(false);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErro(null);

    if (!novoProjetoId) {
      setErro('Selecione um projeto de destino.');
      return;
    }

    if (novoProjetoId === tarefa.projeto_id) {
      setErro('Selecione um projeto diferente do atual.');
      return;
    }

    setSalvando(true);
    const ok = await aoTransferir(tarefa.id, novoProjetoId);
    setSalvando(false);
    if (ok) {
      aoFechar();
    }
  };

  if (projetosDestino.length === 0) {
    return (
      <div className='flex flex-col items-center justify-center gap-2 p-6 text-center border rounded-lg bg-muted/20'>
        <IconAlertCircle className='size-6 text-amber-500' />
        <h4 className='text-sm font-semibold'>Nenhum outro projeto elegível disponível</h4>
        <p className='text-xs text-muted-foreground'>
          Não existem outros projetos ativos com o recurso Tarefas habilitado neste Espaço.
        </p>
        <DialogFooter className='pt-2 w-full'>
          <Button type='button' variant='outline' size='sm' onClick={aoFechar}>
            Fechar
          </Button>
        </DialogFooter>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      {erro && (
        <div className='rounded-md bg-destructive/15 p-2.5 text-xs text-destructive flex items-center gap-2'>
          <IconAlertCircle className='size-4 shrink-0' />
          <span>{erro}</span>
        </div>
      )}

      <div className='space-y-1.5'>
        <Label htmlFor='novo-projeto' className='text-xs font-medium'>
          Novo Projeto de destino *
        </Label>
        <select
          id='novo-projeto'
          value={novoProjetoId}
          onChange={(e) => setNovoProjetoId(e.target.value)}
          required
          className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'
        >
          {projetosDestino.map((p) => (
            <option key={p.id} value={p.id}>
              {p.nome}
            </option>
          ))}
        </select>
      </div>

      <p className='text-xs text-muted-foreground'>
        Esta ação moverá o vínculo da tarefa preservando seu histórico, datas e status.
      </p>

      <DialogFooter className='pt-2'>
        <Button type='button' variant='outline' size='sm' onClick={aoFechar} disabled={salvando}>
          Cancelar
        </Button>
        <Button type='submit' size='sm' disabled={salvando}>
          {salvando ? 'Transferindo...' : 'Confirmar Transferência'}
        </Button>
      </DialogFooter>
    </form>
  );
}

export function DialogTransferirTarefa({
  tarefa,
  projetosElegiveis,
  aoFechar,
  aoTransferir
}: DialogTransferirTarefaProps) {
  const projetosDestino = React.useMemo(() => {
    if (!tarefa) return [];
    return projetosElegiveis.filter((p) => p.id !== tarefa.projeto_id);
  }, [tarefa, projetosElegiveis]);

  if (!tarefa) return null;

  return (
    <Dialog open={Boolean(tarefa)} onOpenChange={(open) => !open && aoFechar()}>
      <DialogContent className='max-w-md'>
        <DialogHeader>
          <DialogTitle className='flex items-center gap-2'>
            <IconArrowsExchange className='size-5 text-primary' />
            <span>Transferir Tarefa</span>
          </DialogTitle>
          <DialogDescription>
            A tarefa <strong>&ldquo;{tarefa.titulo}&rdquo;</strong> será transferida do projeto{' '}
            <strong>{tarefa.nome_projeto || 'atual'}</strong> para outro projeto elegível do mesmo
            Espaço.
          </DialogDescription>
        </DialogHeader>

        <FormTransferirTarefa
          key={tarefa.id}
          tarefa={tarefa}
          projetosDestino={projetosDestino}
          aoFechar={aoFechar}
          aoTransferir={aoTransferir}
        />
      </DialogContent>
    </Dialog>
  );
}
