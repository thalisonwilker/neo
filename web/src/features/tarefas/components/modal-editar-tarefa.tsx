'use client';

import * as React from 'react';
import { useAuth } from '@/features/auth/session';
import { IconAlertCircle } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { ROTULO_PRIORIDADE_TAREFA, ROTULO_STATUS_TAREFA } from '../tarefa-rules';
import type { EditarTarefaPayload, PrioridadeTarefa, StatusTarefa, TarefaDTO } from '../types';
import { listarEpicos } from '@/features/epicos/api';
import type { EpicoDTO } from '@/features/epicos/types';

interface ModalEditarTarefaProps {
  espacoId: string;
  tarefa: TarefaDTO | null;
  aoFechar: () => void;
  aoSalvar: (tarefaId: string, payload: EditarTarefaPayload) => Promise<boolean>;
}

interface FormEditarTarefaProps {
  espacoId: string;
  tarefa: TarefaDTO;
  aoFechar: () => void;
  aoSalvar: (tarefaId: string, payload: EditarTarefaPayload) => Promise<boolean>;
}

function FormEditarTarefa({ espacoId, tarefa, aoFechar, aoSalvar }: FormEditarTarefaProps) {
  const { getToken } = useAuth();
  const [titulo, setTitulo] = React.useState(tarefa.titulo);
  const [descricao, setDescricao] = React.useState(tarefa.descricao || '');
  const [prioridade, setPrioridade] = React.useState<PrioridadeTarefa>(tarefa.prioridade);
  const [status, setStatus] = React.useState<StatusTarefa>(tarefa.status);
  const [dataInicio, setDataInicio] = React.useState(tarefa.data_inicio || '');
  const [prazoFinal, setPrazoFinal] = React.useState(tarefa.prazo_final || '');
  const [estimativaHoras, setEstimativaHoras] = React.useState(
    tarefa.estimativa_horas !== null && tarefa.estimativa_horas !== undefined
      ? String(tarefa.estimativa_horas)
      : ''
  );
  const [epicos, setEpicos] = React.useState<EpicoDTO[]>([]);
  const [epicoId, setEpicoId] = React.useState(tarefa.epico_id || '');
  const [erro, setErro] = React.useState<string | null>(null);
  const [salvando, setSalvando] = React.useState(false);

  React.useEffect(() => {
    let ativo = true;
    const projetoId = tarefa.projeto_id;
    if (!projetoId) return;
    void getToken().then(async (token) => {
      const res = await listarEpicos(token, espacoId, { projetoId });
      if (ativo && res.ok) setEpicos(res.data);
    });
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, tarefa.projeto_id]);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErro(null);

    const tituloLimpo = titulo.trim();
    if (!tituloLimpo) {
      setErro('O título da tarefa é obrigatório.');
      return;
    }
    if (tituloLimpo.length > 150) {
      setErro('O título deve ter no máximo 150 caracteres.');
      return;
    }

    if (dataInicio && prazoFinal && dataInicio > prazoFinal) {
      setErro('A data de início não pode ser posterior ao prazo final.');
      return;
    }

    let horasNum: number | null = null;
    if (estimativaHoras.trim()) {
      horasNum = parseFloat(estimativaHoras);
      if (isNaN(horasNum) || horasNum < 0) {
        setErro('A estimativa de horas deve ser um número não negativo.');
        return;
      }
    }

    setSalvando(true);
    const ok = await aoSalvar(tarefa.id, {
      titulo: tituloLimpo,
      descricao: descricao.trim() || null,
      prioridade,
      status,
      data_inicio: dataInicio || null,
      prazo_final: prazoFinal || null,
      estimativa_horas: horasNum,
      epico_id: epicoId || null
    });

    setSalvando(false);
    if (ok) {
      aoFechar();
    }
  };

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      {erro && (
        <div className='rounded-md bg-destructive/15 p-2.5 text-xs text-destructive flex items-center gap-2'>
          <IconAlertCircle className='size-4 shrink-0' />
          <span>{erro}</span>
        </div>
      )}

      {/* Título */}
      <div className='space-y-1.5'>
        <Label htmlFor='edit-titulo-tarefa' className='text-xs font-medium'>
          Título * (1 a 150 caracteres)
        </Label>
        <Input
          id='edit-titulo-tarefa'
          value={titulo}
          onChange={(e) => setTitulo(e.target.value)}
          maxLength={150}
          required
          className='h-9 text-xs'
        />
      </div>

      <div className='space-y-1.5'>
        <Label htmlFor='edit-epico-tarefa' className='text-xs font-medium'>
          Épico (opcional)
        </Label>
        <select
          id='edit-epico-tarefa'
          value={epicoId}
          onChange={(e) => setEpicoId(e.target.value)}
          disabled={epicos.length === 0}
          className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs'
        >
          <option value=''>{epicos.length ? 'Sem épico' : '(Nenhum épico cadastrado)'}</option>
          {epicos.map((epico) => (
            <option key={epico.id} value={epico.id}>
              {epico.titulo}
            </option>
          ))}
        </select>
      </div>

      {/* Descrição */}
      <div className='space-y-1.5'>
        <Label htmlFor='edit-descricao-tarefa' className='text-xs font-medium'>
          Descrição (opcional)
        </Label>
        <Textarea
          id='edit-descricao-tarefa'
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
          maxLength={5000}
          rows={3}
          className='text-xs resize-none'
        />
      </div>

      {/* Prioridade e Status */}
      <div className='grid grid-cols-2 gap-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='edit-prioridade-tarefa' className='text-xs font-medium'>
            Prioridade
          </Label>
          <select
            id='edit-prioridade-tarefa'
            value={prioridade}
            onChange={(e) => setPrioridade(e.target.value as PrioridadeTarefa)}
            className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'
          >
            {(Object.keys(ROTULO_PRIORIDADE_TAREFA) as PrioridadeTarefa[]).map((p) => (
              <option key={p} value={p}>
                {ROTULO_PRIORIDADE_TAREFA[p]}
              </option>
            ))}
          </select>
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-status-tarefa' className='text-xs font-medium'>
            Status
          </Label>
          <select
            id='edit-status-tarefa'
            value={status}
            onChange={(e) => setStatus(e.target.value as StatusTarefa)}
            className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'
          >
            {(Object.keys(ROTULO_STATUS_TAREFA) as StatusTarefa[]).map((s) => (
              <option key={s} value={s}>
                {ROTULO_STATUS_TAREFA[s]}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Datas e Estimativa */}
      <div className='grid grid-cols-3 gap-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='edit-data-inicio-tarefa' className='text-xs font-medium'>
            Início (opcional)
          </Label>
          <Input
            id='edit-data-inicio-tarefa'
            type='date'
            value={dataInicio}
            onChange={(e) => setDataInicio(e.target.value)}
            className='h-9 text-xs'
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-prazo-final-tarefa' className='text-xs font-medium'>
            Prazo (opcional)
          </Label>
          <Input
            id='edit-prazo-final-tarefa'
            type='date'
            value={prazoFinal}
            onChange={(e) => setPrazoFinal(e.target.value)}
            className='h-9 text-xs'
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-estimativa-horas-tarefa' className='text-xs font-medium'>
            Estimativa (h)
          </Label>
          <Input
            id='edit-estimativa-horas-tarefa'
            type='number'
            step='0.5'
            min='0'
            max='9999.99'
            value={estimativaHoras}
            onChange={(e) => setEstimativaHoras(e.target.value)}
            className='h-9 text-xs'
          />
        </div>
      </div>

      <DialogFooter className='pt-2'>
        <Button type='button' variant='outline' size='sm' onClick={aoFechar} disabled={salvando}>
          Cancelar
        </Button>
        <Button type='submit' size='sm' disabled={salvando}>
          {salvando ? 'Salvando...' : 'Salvar Alterações'}
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalEditarTarefa({
  espacoId,
  tarefa,
  aoFechar,
  aoSalvar
}: ModalEditarTarefaProps) {
  if (!tarefa) return null;

  return (
    <Dialog open={Boolean(tarefa)} onOpenChange={(open) => !open && aoFechar()}>
      <DialogContent className='max-w-lg'>
        <DialogHeader>
          <DialogTitle>Editar Tarefa</DialogTitle>
          <DialogDescription>
            Projeto vinculado: <strong>{tarefa.nome_projeto || 'Projeto'}</strong> (para transferir,
            use a ação Transferir).
          </DialogDescription>
        </DialogHeader>

        <FormEditarTarefa
          key={tarefa.id}
          espacoId={espacoId}
          tarefa={tarefa}
          aoFechar={aoFechar}
          aoSalvar={aoSalvar}
        />
      </DialogContent>
    </Dialog>
  );
}
