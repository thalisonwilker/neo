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
import { editarEpico } from '../api';
import type { EpicoDTO, StatusEpico } from '../types';

interface ModalEditarEpicoProps {
  aberto: boolean;
  onOpenChange: (aberto: boolean) => void;
  espacoId: string;
  epico: EpicoDTO | null;
  onEpicoEditado: () => void;
}

interface FormEditarEpicoProps {
  espacoId: string;
  epico: EpicoDTO;
  onClose: () => void;
  onEpicoEditado: () => void;
}

function FormEditarEpico({ espacoId, epico, onClose, onEpicoEditado }: FormEditarEpicoProps) {
  const { getToken } = useAuth();

  const [titulo, setTitulo] = useState(epico.titulo);
  const [descricao, setDescricao] = useState(epico.descricao || '');
  const [status, setStatus] = useState<StatusEpico>(epico.status);
  const [dataInicio, setDataInicio] = useState(epico.data_inicio || '');
  const [dataAlvo, setDataAlvo] = useState(epico.data_alvo || '');
  const [erroValidacao, setErroValidacao] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErroValidacao(null);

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
    const res = await editarEpico(token, espacoId, epico.id, {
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

    onEpicoEditado();
    onClose();
  };

  return (
    <form onSubmit={handleSubmit} className='space-y-4'>
      <DialogHeader>
        <DialogTitle className='flex items-center gap-2'>
          <IconEdit className='h-5 w-5 text-primary' />
          Editar Épico
        </DialogTitle>
        <DialogDescription>
          {epico.nome_projeto
            ? `Vinculado ao projeto ${epico.nome_projeto}`
            : 'Edite os dados desta iniciativa.'}
        </DialogDescription>
      </DialogHeader>

      {erroValidacao && (
        <div className='p-2.5 text-xs rounded-md bg-destructive/10 text-destructive border border-destructive/20 font-medium'>
          {erroValidacao}
        </div>
      )}

      <div className='space-y-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='edit-epico-titulo' className='text-xs font-semibold'>
            Título do Épico <span className='text-destructive'>*</span>
          </Label>
          <Input
            id='edit-epico-titulo'
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            maxLength={150}
            required
          />
        </div>

        <div className='space-y-1.5'>
          <Label htmlFor='edit-epico-descricao' className='text-xs font-semibold'>
            Descrição (opcional)
          </Label>
          <Textarea
            id='edit-epico-descricao'
            value={descricao}
            onChange={(e) => setDescricao(e.target.value)}
            rows={3}
            maxLength={5000}
          />
        </div>

        <div className='grid grid-cols-1 sm:grid-cols-3 gap-2'>
          <div className='space-y-1.5'>
            <Label htmlFor='edit-epico-status' className='text-xs font-semibold'>
              Status
            </Label>
            <Select
              value={status}
              onValueChange={(val) => setStatus((val as StatusEpico) ?? 'planejamento')}
            >
              <SelectTrigger id='edit-epico-status'>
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
            <Label htmlFor='edit-epico-data-inicio' className='text-xs font-semibold'>
              Data de início
            </Label>
            <Input
              id='edit-epico-data-inicio'
              type='date'
              value={dataInicio}
              onChange={(e) => setDataInicio(e.target.value)}
            />
          </div>

          <div className='space-y-1.5'>
            <Label htmlFor='edit-epico-data-alvo' className='text-xs font-semibold'>
              Data alvo / meta
            </Label>
            <Input
              id='edit-epico-data-alvo'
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
          Salvar Alterações
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalEditarEpico({ aberto, onOpenChange, epico, ...props }: ModalEditarEpicoProps) {
  return (
    <Dialog open={aberto} onOpenChange={onOpenChange}>
      <DialogContent className='sm:max-w-md'>
        {aberto && epico && (
          <FormEditarEpico {...props} epico={epico} onClose={() => onOpenChange(false)} />
        )}
      </DialogContent>
    </Dialog>
  );
}
