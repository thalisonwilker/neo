'use client';

import * as React from 'react';
import { useAuth } from '@/features/auth/session';
import Link from 'next/link';
import { IconAlertCircle, IconPlus } from '@tabler/icons-react';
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
import type {
  CriarTarefaPayload,
  PrioridadeTarefa,
  ProjetoElegivelDTO,
  StatusTarefa
} from '../types';
import { listarEpicos } from '@/features/epicos/api';
import type { EpicoDTO } from '@/features/epicos/types';

interface ModalNovaTarefaProps {
  aberto: boolean;
  espacoId: string;
  projetosElegiveis: ProjetoElegivelDTO[];
  exigeProjeto?: boolean;
  projetoIdInicial?: string;
  aoFechar: () => void;
  aoCriar: (payload: CriarTarefaPayload, chaveIdempotencia: string) => Promise<boolean>;
}

interface FormNovaTarefaProps {
  espacoId: string;
  projetosElegiveis: ProjetoElegivelDTO[];
  exigeProjeto?: boolean;
  projetoIdInicial?: string;
  aoFechar: () => void;
  aoCriar: (payload: CriarTarefaPayload, chaveIdempotencia: string) => Promise<boolean>;
}

function FormNovaTarefa({
  espacoId,
  projetosElegiveis,
  exigeProjeto = true,
  projetoIdInicial,
  aoFechar,
  aoCriar
}: FormNovaTarefaProps) {
  const { getToken } = useAuth();
  const [projetoId, setProjetoId] = React.useState(() => {
    if (!exigeProjeto) return '';
    if (projetoIdInicial && projetosElegiveis.some((p) => p.id === projetoIdInicial)) {
      return projetoIdInicial;
    }
    return projetosElegiveis[0]?.id || '';
  });
  const [titulo, setTitulo] = React.useState('');
  const [descricao, setDescricao] = React.useState('');
  const [prioridade, setPrioridade] = React.useState<PrioridadeTarefa>('normal');
  const [status, setStatus] = React.useState<StatusTarefa>('pendente');
  const [dataInicio, setDataInicio] = React.useState('');
  const [prazoFinal, setPrazoFinal] = React.useState('');
  const [estimativaHoras, setEstimativaHoras] = React.useState('');
  const [epicosDoProjeto, setEpicosDoProjeto] = React.useState<{
    projetoId: string;
    itens: EpicoDTO[];
  } | null>(null);
  const epicos = epicosDoProjeto?.projetoId === projetoId ? epicosDoProjeto.itens : [];
  const [epicoId, setEpicoId] = React.useState('');
  const [erro, setErro] = React.useState<string | null>(null);
  const [salvando, setSalvando] = React.useState(false);

  React.useEffect(() => {
    let ativo = true;
    if (projetoId) {
      void getToken().then(async (token) => {
        const res = await listarEpicos(token, espacoId, { projetoId });
        if (ativo && res.ok) setEpicosDoProjeto({ projetoId, itens: res.data });
      });
    }
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, projetoId]);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErro(null);

    if (exigeProjeto && !projetoId) {
      setErro('Selecione obrigatoriamente um projeto para vincular a tarefa.');
      return;
    }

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
    const chaveIdempotencia = `tarefa-${crypto.randomUUID()}`;
    const ok = await aoCriar(
      {
        projeto_id: exigeProjeto ? projetoId : undefined,
        titulo: tituloLimpo,
        descricao: descricao.trim() || null,
        prioridade,
        status,
        data_inicio: dataInicio || null,
        prazo_final: prazoFinal || null,
        estimativa_horas: horasNum,
        epico_id: epicoId || null
      },
      chaveIdempotencia
    );

    setSalvando(false);
    if (ok) {
      aoFechar();
    }
  };

  const semProjetosElegiveis = exigeProjeto && projetosElegiveis.length === 0;

  if (semProjetosElegiveis) {
    return (
      <div className='flex flex-col items-center justify-center gap-3 p-6 text-center border rounded-lg bg-muted/20'>
        <IconAlertCircle className='size-8 text-amber-500' />
        <h4 className='text-sm font-semibold'>Nenhum projeto elegível encontrado</h4>
        <p className='text-xs text-muted-foreground max-w-sm'>
          Para criar uma tarefa, você precisa ter ao menos um projeto ativo com o recurso de Tarefas
          habilitado.
        </p>
        <div className='flex gap-2 mt-2'>
          <Link
            href={`/dashboard/espacos/${espacoId}/projetos/novo`}
            className='inline-flex items-center gap-1 text-xs font-medium text-primary underline underline-offset-4'
            onClick={aoFechar}
          >
            <IconPlus className='size-3.5' />
            Criar novo Projeto
          </Link>
        </div>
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

      {/* Projeto Vinculado */}
      {exigeProjeto && (
        <div className='space-y-1.5'>
          <Label htmlFor='projeto-vinculado' className='text-xs font-medium'>
            Projeto vinculado *
          </Label>
          <select
            id='projeto-vinculado'
            value={projetoId}
            onChange={(e) => {
              setProjetoId(e.target.value);
              setEpicoId('');
            }}
            required
            className='w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring'
          >
            {projetosElegiveis.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nome}
              </option>
            ))}
          </select>
        </div>
      )}

      {exigeProjeto && (
        <div className='space-y-1.5'>
          <Label htmlFor='epico-tarefa' className='text-xs font-medium'>
            Épico (opcional)
          </Label>
          <select
            id='epico-tarefa'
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
      )}

      {/* Título */}
      <div className='space-y-1.5'>
        <Label htmlFor='titulo-tarefa' className='text-xs font-medium'>
          Título * (1 a 150 caracteres)
        </Label>
        <Input
          id='titulo-tarefa'
          value={titulo}
          onChange={(e) => setTitulo(e.target.value)}
          maxLength={150}
          required
          placeholder='Ex: Implementar autenticação JWT'
          className='h-9 text-xs'
        />
      </div>

      {/* Descrição */}
      <div className='space-y-1.5'>
        <Label htmlFor='descricao-tarefa' className='text-xs font-medium'>
          Descrição (opcional)
        </Label>
        <Textarea
          id='descricao-tarefa'
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
          maxLength={5000}
          rows={3}
          placeholder='Detalhes e contexto da tarefa...'
          className='text-xs resize-none'
        />
      </div>

      {/* Prioridade e Status */}
      <div className='grid grid-cols-2 gap-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='prioridade-tarefa' className='text-xs font-medium'>
            Prioridade
          </Label>
          <select
            id='prioridade-tarefa'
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
          <Label htmlFor='status-tarefa' className='text-xs font-medium'>
            Status
          </Label>
          <select
            id='status-tarefa'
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
          <Label htmlFor='data-inicio-tarefa' className='text-xs font-medium'>
            Início (opcional)
          </Label>
          <Input
            id='data-inicio-tarefa'
            type='date'
            value={dataInicio}
            onChange={(e) => setDataInicio(e.target.value)}
            className='h-9 text-xs'
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='prazo-final-tarefa' className='text-xs font-medium'>
            Prazo (opcional)
          </Label>
          <Input
            id='prazo-final-tarefa'
            type='date'
            value={prazoFinal}
            onChange={(e) => setPrazoFinal(e.target.value)}
            className='h-9 text-xs'
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='estimativa-horas-tarefa' className='text-xs font-medium'>
            Estimativa (h)
          </Label>
          <Input
            id='estimativa-horas-tarefa'
            type='number'
            step='0.5'
            min='0'
            max='9999.99'
            placeholder='Ex: 8'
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
          {salvando ? 'Criando...' : 'Criar Tarefa'}
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalNovaTarefa({
  aberto,
  espacoId,
  projetosElegiveis,
  exigeProjeto = true,
  projetoIdInicial,
  aoFechar,
  aoCriar
}: ModalNovaTarefaProps) {
  return (
    <Dialog open={aberto} onOpenChange={(open) => !open && aoFechar()}>
      <DialogContent className='max-w-lg'>
        <DialogHeader>
          <DialogTitle>Nova Tarefa</DialogTitle>
          <DialogDescription>
            {exigeProjeto
              ? 'Toda tarefa deve estar obrigatoriamente vinculada a um projeto elegível do Espaço.'
              : 'Tarefa avulsa do Espaço, sem projeto.'}
          </DialogDescription>
        </DialogHeader>

        {aberto && (
          <FormNovaTarefa
            key={String(aberto) + (projetoIdInicial || '')}
            espacoId={espacoId}
            projetosElegiveis={projetosElegiveis}
            exigeProjeto={exigeProjeto}
            projetoIdInicial={projetoIdInicial}
            aoFechar={aoFechar}
            aoCriar={aoCriar}
          />
        )}
      </DialogContent>
    </Dialog>
  );
}
