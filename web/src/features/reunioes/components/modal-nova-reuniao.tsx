import React, { useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconCalendar, IconLoader2 } from '@tabler/icons-react';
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
import { criarReuniao } from '../api';

interface ModalNovaReuniaoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  espacoId: string;
  projetos: ProjetoElegivelDTO[];
  projetoIdInicial?: string;
  onReuniaoCriada: () => void;
}

interface FormNovaReuniaoProps {
  espacoId: string;
  projetos: ProjetoElegivelDTO[];
  projetoIdInicial?: string;
  onClose: () => void;
  onReuniaoCriada: () => void;
}

function FormNovaReuniao({
  espacoId,
  projetos,
  projetoIdInicial,
  onClose,
  onReuniaoCriada
}: FormNovaReuniaoProps) {
  const { getToken } = useAuth();

  const [titulo, setTitulo] = useState('');
  const [projetoId, setProjetoId] = useState<string>(projetoIdInicial || 'geral');

  const [dataInicio, setDataInicio] = useState(() => {
    const agora = new Date();
    agora.setMinutes(0, 0, 0);
    agora.setHours(agora.getHours() + 1);
    const tzOffset = agora.getTimezoneOffset() * 60000;
    return new Date(agora.getTime() - tzOffset).toISOString().slice(0, 16);
  });

  const [dataFim, setDataFim] = useState(() => {
    const agora = new Date();
    agora.setMinutes(0, 0, 0);
    agora.setHours(agora.getHours() + 2);
    const tzOffset = agora.getTimezoneOffset() * 60000;
    return new Date(agora.getTime() - tzOffset).toISOString().slice(0, 16);
  });

  const [linkUrl, setLinkUrl] = useState('');
  const [pauta, setPauta] = useState('');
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
    const res = await criarReuniao(token, espacoId, {
      titulo: tituloTrim,
      projeto_id: projetoId === 'geral' ? null : projetoId,
      data_inicio: new Date(dataInicio).toISOString(),
      data_fim: dataFim ? new Date(dataFim).toISOString() : null,
      link_url: linkUrl.trim() || null,
      pauta: pauta.trim() || null,
      status: 'agendada'
    });
    setSalvando(false);

    if (!res.ok) {
      setErroValidacao(res.erro.mensagem);
      return;
    }

    onReuniaoCriada();
    onClose();
  };

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      <DialogHeader>
        <DialogTitle className='flex items-center gap-2'>
          <IconCalendar className='h-5 w-5 text-primary' />
          Agendar Reunião
        </DialogTitle>
        <DialogDescription>
          Cadastre alinhamentos síncronos com link de videochamada e pauta.
        </DialogDescription>
      </DialogHeader>

      {erroValidacao && (
        <div className='p-2.5 text-xs rounded-md bg-destructive/10 text-destructive border border-destructive/20 font-medium'>
          {erroValidacao}
        </div>
      )}

      <div className='space-y-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='reuniao-titulo' className='text-xs font-semibold'>
            Título da Reunião <span className='text-destructive'>*</span>
          </Label>
          <Input
            id='reuniao-titulo'
            aria-label='Título'
            placeholder='Ex.: Daily / Alinhamento de Sprint'
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            maxLength={150}
            required
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='reuniao-projeto' className='text-xs font-semibold'>
            Projeto Relacionado (opcional)
          </Label>
          <Select value={projetoId} onValueChange={(val) => setProjetoId(val ?? 'geral')}>
            <SelectTrigger id='reuniao-projeto'>
              <SelectValue placeholder='Selecione o projeto' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='geral'>Geral do Espaço (sem projeto)</SelectItem>
              {projetos.map((p) => (
                <SelectItem key={p.id} value={p.id}>
                  {p.nome}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className='grid grid-cols-1 sm:grid-cols-2 gap-2'>
          <div className='space-y-1.5'>
            <Label htmlFor='reuniao-inicio' className='text-xs font-semibold'>
              Início <span className='text-destructive'>*</span>
            </Label>
            <Input
              id='reuniao-inicio'
              aria-label='Início'
              type='datetime-local'
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
              required
            />
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='reuniao-fim' className='text-xs font-semibold'>
              Fim / Término
            </Label>
            <Input
              id='reuniao-fim'
              aria-label='Fim'
              type='datetime-local'
              value={dataFim}
              onChange={(e) => setDataFim(e.target.value)}
            />
          </div>
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='reuniao-link' className='text-xs font-semibold'>
            Link de Videochamada (Meet, Teams, Zoom)
          </Label>
          <Input
            id='reuniao-link'
            aria-label='Link de videochamada'
            type='url'
            placeholder='https://meet.google.com/...'
            value={linkUrl}
            onChange={(e) => setLinkUrl(e.target.value)}
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='reuniao-pauta' className='text-xs font-semibold'>
            Pauta / Anotações
          </Label>
          <Textarea
            id='reuniao-pauta'
            placeholder='Tópicos da conversa, links úteis e decisões...'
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
          Agendar Reunião
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalNovaReuniao({ aberto, onOpenChange, ...props }: ModalNovaReuniaoProps) {
  return (
    <Dialog open={aberto} onOpenChange={onOpenChange}>
      <DialogContent className='sm:max-w-md'>
        {aberto && <FormNovaReuniao {...props} onClose={() => onOpenChange(false)} />}
      </DialogContent>
    </Dialog>
  );
}
