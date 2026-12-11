import React, { useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconLoader2, IconStack2 } from '@tabler/icons-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import type { ProjetoElegivelDTO } from '@/features/tarefas/types';
import { criarEpico } from '../api';
import type { StatusEpico } from '../types';

interface ModalNovoEpicoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  espacoId: string;
  projetos: ProjetoElegivelDTO[];
  projetoIdInicial?: string;
  onEpicoCriado: () => void;
}

interface FormNovoEpicoProps {
  espacoId: string;
  projetos: ProjetoElegivelDTO[];
  projetoIdInicial?: string;
  onClose: () => void;
  onEpicoCriado: () => void;
}

function FormNovoEpico({
  espacoId,
  projetos,
  projetoIdInicial,
  onClose,
  onEpicoCriado
}: FormNovoEpicoProps) {
  const { getToken } = useAuth();

  const [projetoId, setProjetoId] = useState<string>(() => {
    if (projetoIdInicial) return projetoIdInicial;
    return projetos[0]?.id || '';
  });
  const [titulo, setTitulo] = useState('');
  const [descricao, setDescricao] = useState('');
  const [status, setStatus] = useState<StatusEpico>('planejamento');
  const [dataInicio, setDataInicio] = useState('');
  const [dataAlvo, setDataAlvo] = useState('');
  const [erroValidacao, setErroValidacao] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErroValidacao(null);

    if (!projetoId) {
      setErroValidacao('Selecione um projeto para o épico.');
      return;
    }

    const tituloTrim = titulo.trim();
    if (!tituloTrim) {
      setErroValidacao('O título do épico é obrigatório.');
      return;
    }
    if (tituloTrim.length > 150) {
      setErroValidacao('O título não pode exceder 150 caracteres.');
      return;
    }

    if (descricao && descricao.length > 5000) {
      setErroValidacao('A descrição não pode exceder 5000 caracteres.');
      return;
    }

    if (dataInicio && dataAlvo && dataAlvo < dataInicio) {
      setErroValidacao('A data alvo não pode ser anterior à data de início.');
      return;
    }

    setSalvando(true);
    const token = await getToken();
    const res = await criarEpico(token, espacoId, {
      projeto_id: projetoId,
      titulo: tituloTrim,
      descricao: descricao.trim() || null,
      status,
      data_inicio: dataInicio || null,
      data_alvo: dataAlvo || null
    });
    setSalvando(false);

    if (!res.ok) {
      setErroValidacao(res.erro.mensagem);
      return;
    }

    onEpicoCriado();
    onClose();
  };

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      <DialogHeader>
        <DialogTitle className='flex items-center gap-2'>
          <IconStack2 className='h-5 w-5 text-primary' />
          Novo Épico
        </DialogTitle>
        <DialogDescription>
          Crie uma iniciativa macro que agrupa e acompanha o progresso de tarefas.
        </DialogDescription>
      </DialogHeader>

      {erroValidacao && (
        <div className='p-2.5 text-xs rounded-md bg-destructive/10 text-destructive border border-destructive/20 font-medium'>
          {erroValidacao}
        </div>
      )}

      <div className='space-y-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='epico-projeto' className='text-xs font-semibold'>
            Projeto vinculado <span className='text-destructive'>*</span>
          </Label>
          <Select value={projetoId} onValueChange={(val) => setProjetoId(val ?? '')}>
            <SelectTrigger id='epico-projeto'>
              <SelectValue placeholder='Selecione o projeto' />
            </SelectTrigger>
            <SelectContent>
              {projetos.map((p) => (
                <SelectItem key={p.id} value={p.id}>
                  {p.nome}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='epico-titulo' className='text-xs font-semibold'>
            Título do Épico <span className='text-destructive'>*</span>
          </Label>
          <Input
            id='epico-titulo'
            placeholder='Ex.: Infraestrutura Base e Autenticação'
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            maxLength={150}
            required
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='epico-descricao' className='text-xs font-semibold'>
            Descrição (opcional)
          </Label>
          <Textarea
            id='epico-descricao'
            placeholder='Objetivos e escopo macro desta iniciativa...'
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            rows={3}
            maxLength={5000}
          />
        </div>

        <div className='grid grid-cols-1 sm:grid-cols-3 gap-2'>
          <div className='space-y-1.5'>
            <Label htmlFor='epico-status' className='text-xs font-semibold'>
              Status
            </Label>
            <Select
              value={status}
              onValueChange={(val) => setStatus((val as StatusEpico) ?? 'planejamento')}
            >
              <SelectTrigger id='epico-status'>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='planejamento'>Planejamento</SelectItem>
                <SelectItem value='em_andamento'>Em andamento</SelectItem>
                <SelectItem value='concluido'>Concluído</SelectItem>
                <SelectItem value='cancelado'>Cancelado</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='epico-data-inicio' className='text-xs font-semibold'>
              Data de início
            </Label>
            <Input
              id='epico-data-inicio'
              type='date'
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
            />
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='epico-data-alvo' className='text-xs font-semibold'>
              Data alvo / meta
            </Label>
            <Input
              id='epico-data-alvo'
              type='date'
              value={dataAlvo}
              onChange={(e) => setDataAlvo(e.target.value)}
            />
          </div>
        </div>
      </div>

      <DialogFooter className='pt-2'>
        <Button type='button' variant='outline' onClick={onClose} disabled={salvando}>
          Cancelar
        </Button>
        <Button type='submit' disabled={salvando}>
          {salvando && <IconLoader2 className='h-4 w-4 mr-2 animate-spin' />}
          Criar Épico
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalNovoEpico({ aberto, onOpenChange, ...props }: ModalNovoEpicoProps) {
  return (
    <Dialog open={aberto} onOpenChange={onOpenChange}>
      <DialogContent className='sm:max-w-md'>
        {aberto && <FormNovoEpico {...props} onClose={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  );
}
