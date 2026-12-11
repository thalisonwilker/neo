'use client';

import { useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconAlertCircle, IconLoader2 } from '@tabler/icons-react';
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
import { criarLancamento, editarLancamento } from '../api';
import { centavosParaEntrada, converterParaCentavos } from '../moeda';
import type { LancamentoDTO, ProjetoOrcamentoDTO, TipoLancamento } from '../types';

interface ModalLancamentoProps {
  aberto: boolean;
  espacoId: string;
  tipo: TipoLancamento;
  projetos: ProjetoOrcamentoDTO[];
  lancamento: LancamentoDTO | null;
  aoFechar: () => void;
  aoSalvar: () => void;
}

const CLASSE_CAMPO =
  'w-full h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring';

function hojeIso(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function Formulario({
  espacoId,
  tipo,
  projetos,
  lancamento,
  aoFechar,
  aoSalvar
}: Omit<ModalLancamentoProps, 'aberto'>) {
  const { getToken } = useAuth();
  const [valor, setValor] = useState(
    lancamento ? centavosParaEntrada(lancamento.valor_centavos) : ''
  );
  const [data, setData] = useState(lancamento?.data ?? hojeIso());
  const [descricao, setDescricao] = useState(lancamento?.descricao ?? '');
  const [projetoId, setProjetoId] = useState(lancamento?.projeto_id ?? '');
  const [erro, setErro] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);
  const rotulo = tipo === 'receita' ? 'receita' : 'despesa';

  const enviar = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErro(null);
    const centavos = converterParaCentavos(valor);
    if (centavos === null) {
      setErro('Informe um valor maior que zero, por exemplo 1.250,00.');
      return;
    }
    if (!descricao.trim()) {
      setErro('A descrição é obrigatória.');
      return;
    }
    if (!data) {
      setErro('Informe a data.');
      return;
    }
    setSalvando(true);
    const payload = {
      tipo,
      valor_centavos: centavos,
      data,
      descricao: descricao.trim(),
      projeto_id: projetoId || null
    };
    const token = await getToken();
    const res = lancamento
      ? await editarLancamento(token, espacoId, lancamento.id, payload)
      : await criarLancamento(token, espacoId, payload);
    setSalvando(false);
    if (res.ok) {
      aoSalvar();
      aoFechar();
    } else {
      setErro(res.erro.mensagem);
    }
  };

  return (
    <form onSubmit={enviar} className='space-y-4'>
      {erro && (
        <div
          role='alert'
          className='bg-destructive/15 text-destructive flex items-center gap-2 rounded-md p-2.5 text-xs'
        >
          <IconAlertCircle className='size-4 shrink-0' />
          <span>{erro}</span>
        </div>
      )}
      <div className='grid grid-cols-2 gap-3'>
        <div className='space-y-1.5'>
          <Label htmlFor='lanc-valor' className='text-xs font-medium'>
            Valor (R$) *
          </Label>
          <Input
            id='lanc-valor'
            inputMode='decimal'
            placeholder='0,00'
            value={valor}
            onChange={(e) => setValor(e.target.value)}
            className='h-9 text-xs'
          />
        </div>
        <div className='space-y-1.5'>
          <Label htmlFor='lanc-data' className='text-xs font-medium'>
            Data *
          </Label>
          <Input
            id='lanc-data'
            type='date'
            value={data}
            onChange={(e) => setData(e.target.value)}
            className='h-9 text-xs'
          />
        </div>
      </div>
      <div className='space-y-1.5'>
        <Label htmlFor='lanc-descricao' className='text-xs font-medium'>
          Descrição * (até 200 caracteres)
        </Label>
        <Input
          id='lanc-descricao'
          maxLength={200}
          placeholder={
            tipo === 'receita' ? 'Ex.: Parcela 1 do cliente' : 'Ex.: Hospedagem do servidor'
          }
          value={descricao}
          onChange={(e) => setDescricao(e.target.value)}
          className='h-9 text-xs'
        />
      </div>
      <div className='space-y-1.5'>
        <Label htmlFor='lanc-projeto' className='text-xs font-medium'>
          Projeto (opcional)
        </Label>
        <select
          id='lanc-projeto'
          value={projetoId}
          onChange={(e) => setProjetoId(e.target.value)}
          className={CLASSE_CAMPO}
        >
          <option value=''>Sem projeto</option>
          {projetos.map((p) => (
            <option key={p.id} value={p.id}>
              {p.nome}
            </option>
          ))}
        </select>
      </div>
      <DialogFooter>
        <Button type='button' variant='outline' size='sm' onClick={aoFechar} disabled={salvando}>
          Cancelar
        </Button>
        <Button type='submit' size='sm' disabled={salvando}>
          {salvando && <IconLoader2 className='mr-1.5 size-3.5 animate-spin' />}
          {lancamento ? 'Salvar alterações' : `Registrar ${rotulo}`}
        </Button>
      </DialogFooter>
    </form>
  );
}

export function ModalLancamento(props: ModalLancamentoProps) {
  const { aberto, tipo, lancamento, aoFechar } = props;
  const rotulo = tipo === 'receita' ? 'receita' : 'despesa';
  return (
    <Dialog open={aberto} onOpenChange={(open) => !open && aoFechar()}>
      <DialogContent className='max-w-md'>
        <DialogHeader>
          <DialogTitle>{lancamento ? `Editar ${rotulo}` : `Nova ${rotulo}`}</DialogTitle>
          <DialogDescription>
            Valores em reais (BRL). O saldo é calculado como receitas menos despesas.
          </DialogDescription>
        </DialogHeader>
        {aberto && <Formulario key={lancamento?.id ?? 'novo'} {...props} />}
      </DialogContent>
    </Dialog>
  );
}
