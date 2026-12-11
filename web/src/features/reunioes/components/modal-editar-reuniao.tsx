import React, { useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconEdit, IconLoader2 } from '@tabler/icons-react';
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
import { editarReuniao } from '../api';
import type { ReuniaoDTO, StatusReuniao } from '../types';

interface ModalEditarReuniaoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  espacoId: string;
  reuniao: ReuniaoDTO | null;
  projetos: ProjetoElegivelDTO[];
  onReuniaoEditada: () => void;
}

interface FormEditarReuniaoProps {
  espacoId: string;
  reuniao: ReuniaoDTO;
  projetos: ProjetoElegivelDTO[];
  onClose: () => void;
  onReuniaoEditada: () => void;
}

function FormEditarReuniao({
  espacoId,
  reuniao,
  projetos,
  onClose,
  onReuniaoEditada
}: FormEditarReuniaoProps) {
  const { getToken } = useAuth();

  const [titulo, setTitulo] = useState(reuniao.titulo);
  const [projetoId, setProjetoId] = useState<string>(reuniao.projeto_id || 'geral');

  const [dataInicio, setDataInicio] = useState(() => {
    const dInicio = new Date(reuniao.data_inicio);
    const tzOffset = dInicio.getTimezoneOffset() * 60000;
    return new Date(dInicio.getTime() - tzOffset).toISOString().slice(0, 16);
  });

  const [dataFim, setDataFim] = useState(() => {
    const dFim = new Date(reuniao.data_fim);
    const tzOffset = dFim.getTimezoneOffset() * 60000;
    return new Date(dFim.getTime() - tzOffset).toISOString().slice(0, 16);
  });

  const [linkUrl, setLinkUrl] = useState(reuniao.link_url || '');
  const [pauta, setPauta] = useState(reuniao.pauta || '');
  const [status, setStatus] = useState<StatusReuniao>(reuniao.status);
  const [erroValidacao, setErroValidacao] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErroValidacao(null);

    const tituloTrim = titulo.trim();
    if (!tituloTrim) {
      setErroValidacao('O título da reunião é obrigatório.');
      return;
    }
    if (tituloTrim.length > 150) {
      setErroValidacao('O título não pode exceder 150 caracteres.');
      return;
    }

    if (!dataInicio) {
      setErroValidacao('A data e horário de início são obrigatórios.');
      return;
    }

    if (dataFim && dataFim < dataInicio) {
      setErroValidacao('O horário de término não pode ser anterior ao início.');
      return;
    }

    if (linkUrl.trim()) {
      try {
        const url = new URL(linkUrl.trim());
        if (url.protocol !== 'http:' && url.protocol !== 'https:') {
          setErroValidacao('O link da chamada deve iniciar com http:// ou https://');
          return;
        }
      } catch {
        setErroValidacao('Informe uma URL válida para o link da chamada.');
        return;
      }
    }

    if (pauta && pauta.length > 5000) {
      setErroValidacao('A pauta não pode exceder 5000 caracteres.');
      return;
    }

    setSalvando(true);
    const token = await getToken();
    const res = await editarReuniao(token, espacoId, reuniao.id, {
      titulo: tituloTrim,
      projeto_id: projetoId === 'geral' ? null : projetoId,
      data_inicio: new Date(dataInicio).toISOString(),
      data_fim: dataFim ? new Date(dataFim).toISOString() : null,
      link_url: linkUrl.trim() || null,
      pauta: pauta.trim() || null,
      status
    });
    setSalvando(false);

    if (!res.ok) {
      setErroValidacao(res.erro.mensagem);
      return;
    }

    onReuniaoEditada();
    onClose();
  };

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      <DialogHeader>
        <DialogTitle className='flex items-center gap-2'>
          <IconEdit className='h-5 w-5 text-primary' />
          Editar Reunião
        </DialogTitle>
        <DialogDescription>
          Atualize horários, link da chamada e pauta desta reunião.
        </DialogDescription>
      </DialogHeader>

      {erroValidacao && (
        <div className='p-2.5 text-xs rounded-md bg-destructive/10 text-destructive border border-destructive/20 font-medium'>
          {erroValidacao}
        </div>
      )}

      <div className='space-y-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='edit-reuniao-titulo' className='text-xs font-semibold'>
            Título da Reunião <span className='text-destructive'>*</span>
          </Label>
          <Input
            id='edit-reuniao-titulo'
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            maxLength={150}
            required
          />
        </div>

        <div className='grid grid-cols-1 sm:grid-cols-2 gap-2'>
          <div className='space-y-1.5'>
            <Label htmlFor='edit-reuniao-projeto' className='text-xs font-semibold'>
              Projeto Relacionado
            </Label>
            <Select value={projetoId} onValueChange={(val) => setProjetoId(val ?? 'geral')}>
              <SelectTrigger id='edit-reuniao-projeto'>
                <SelectValue placeholder='Selecione o projeto' />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='geral'>Geral do Espaço</SelectItem>
                {projetos.map((p) => (
                  <SelectItem key={p.id} value={p.id}>
                    {p.nome}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='edit-reuniao-status' className='text-xs font-semibold'>
              Status
            </Label>
            <Select
              value={status}
              onValueChange={(val) => setStatus((val as StatusReuniao) ?? 'agendada')}
            >
              <SelectTrigger id='edit-reuniao-status'>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='agendada'>Agendada</SelectItem>
                <SelectItem value='realizada'>Realizada</SelectItem>
                <SelectItem value='cancelada'>Cancelada</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className='grid grid-cols-1 sm:grid-cols-2 gap-2'>
          <div className='space-y-1.5'>
            <Label htmlFor='edit-reuniao-inicio' className='text-xs font-semibold'>
              Início <span className='text-destructive'>*</span>
            </Label>
            <Input
              id='edit-reuniao-inicio'
              type='datetime-local'
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
              required
            />
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='edit-reuniao-fim' className='text-xs font-semibold'>
              Término
            </Label>
            <Input
              id='edit-reuniao-fim'
              type='datetime-local'
              value={dataFim}
              onChange={(e) => setDataFim(e.target.value)}
            />
          </div>
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-reuniao-link' className='text-xs font-semibold'>
            Link da Videochamada
          </Label>
          <Input
            id='edit-reuniao-link'
            type='url'
            value={linkUrl}
            onChange={(e) => setLinkUrl(e.target.value)}
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-reuniao-pauta' className='text-xs font-semibold'>
            Pauta / Anotações
          </Label>
          <Textarea
            id='edit-reuniao-pauta'
            value={pauta}
            onChange={(e) => setPauta(e.target.value)}
            rows={3}
            maxLength={5000}
          />
        </div>
      </div>

      <DialogFooter className='pt-2'>
        <Button type='button' variant='outline' onClick={onClose} disabled={salvando}>
          Cancelar
        </Button>
        <Button type='submit' disabled={salvando}>
          {salvando && <IconLoader2 className='h-4 w-4 mr-2 animate-spin' />}
          Salvar Alterações
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalEditarReuniao({
  aberto,
  onOpenChange,
  reuniao,
  ...props
}: ModalEditarReuniaoProps) {
  return (
    <Dialog open={aberto} onOpenChange={onOpenChange}>
      <DialogContent className='sm:max-w-md'>
        {aberto && reuniao && (
          <FormEditarReuniao {...props} reuniao={reuniao} onClose={() => onOpenChange(false)} />
        )}
      </DialogContent>
    </Dialog>
  );
}
