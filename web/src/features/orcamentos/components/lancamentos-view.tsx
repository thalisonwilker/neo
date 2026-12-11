'use client';

import { useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconEdit, IconLoader2, IconPlus, IconSearch, IconTrash } from '@tabler/icons-react';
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
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { excluirLancamento, listarLancamentos, obterResumoOrcamento } from '../api';
import { formatarBRL, formatarData, mesAtual } from '../moeda';
import type {
  ListaLancamentosDTO,
  LancamentoDTO,
  ProjetoOrcamentoDTO,
  TipoLancamento
} from '../types';
import { GuardaOrcamentos } from './guarda-orcamentos';
import { ModalLancamento } from './modal-lancamento';

const TEXTOS: Record<
  TipoLancamento,
  { titulo: string; singular: string; vazio: string; cor: string }
> = {
  receita: {
    titulo: 'Receitas',
    singular: 'receita',
    vazio: 'Nenhuma receita encontrada para os filtros selecionados.',
    cor: 'text-emerald-500'
  },
  despesa: {
    titulo: 'Despesas',
    singular: 'despesa',
    vazio: 'Nenhuma despesa encontrada para os filtros selecionados.',
    cor: 'text-amber-500'
  }
};

const CLASSE_SELECT =
  'h-9 rounded-md border border-input bg-background px-3 py-1 text-xs shadow-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring';

export function LancamentosView({ espacoId, tipo }: { espacoId: string; tipo: TipoLancamento }) {
  return (
    <GuardaOrcamentos espacoId={espacoId} titulo={TEXTOS[tipo].titulo}>
      {() => <Conteudo espacoId={espacoId} tipo={tipo} />}
    </GuardaOrcamentos>
  );
}

function Conteudo({ espacoId, tipo }: { espacoId: string; tipo: TipoLancamento }) {
  const { getToken } = useAuth();
  const textos = TEXTOS[tipo];
  const [mes, setMes] = useState(mesAtual());
  const [todosOsMeses, setTodosOsMeses] = useState(false);
  const [projetoId, setProjetoId] = useState('');
  const [busca, setBusca] = useState('');
  const [pagina, setPagina] = useState(1);
  const [dados, setDados] = useState<ListaLancamentosDTO | null>(null);
  const [projetos, setProjetos] = useState<ProjetoOrcamentoDTO[]>([]);
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [modalAberto, setModalAberto] = useState(false);
  const [editando, setEditando] = useState<LancamentoDTO | null>(null);
  const [excluindo, setExcluindo] = useState<LancamentoDTO | null>(null);

  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let ativo = true;
    void (async () => {
      const res = await listarLancamentos(await getToken(), espacoId, {
        tipo,
        mes: todosOsMeses ? undefined : mes,
        projeto_id: projetoId || undefined,
        busca: busca.trim() || undefined,
        pagina
      });
      if (!ativo) return;
      if (res.ok) {
        setDados(res.data);
        setErro(null);
      } else {
        setErro(res.erro.mensagem);
      }
      setCarregando(false);
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, tipo, mes, todosOsMeses, projetoId, busca, pagina, recarga]);

  const carregar = () => {
    setCarregando(true);
    setErro(null);
    setRecarga((n) => n + 1);
  };

  useEffect(() => {
    let ativo = true;
    void (async () => {
      const res = await obterResumoOrcamento(await getToken(), espacoId);
      if (ativo && res.ok) {
        setProjetos(
          res.data.por_projeto
            .filter((l) => l.projeto_id !== null)
            .map((l) => ({ id: l.projeto_id as string, nome: l.nome }))
        );
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken]);

  const confirmarExclusao = async () => {
    if (!excluindo) return;
    const res = await excluirLancamento(await getToken(), espacoId, excluindo.id);
    setExcluindo(null);
    if (res.ok) carregar();
    else setErro(res.erro.mensagem);
  };

  const totalFiltro =
    tipo === 'receita' ? dados?.total_receitas_centavos : dados?.total_despesas_centavos;

  return (
    <>
      <div className='flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between'>
        <div className='space-y-1'>
          <h1 className='text-2xl font-bold tracking-tight'>{textos.titulo}</h1>
          <p className='text-muted-foreground text-xs'>
            {tipo === 'receita'
              ? 'Entradas de dinheiro dos projetos e do Espaço.'
              : 'Custos e saídas de dinheiro dos projetos e do Espaço.'}
          </p>
        </div>
        <Button
          size='sm'
          className='gap-1.5 self-start'
          onClick={() => {
            setEditando(null);
            setModalAberto(true);
          }}
        >
          <IconPlus className='size-4' />
          Nova {textos.singular}
        </Button>
      </div>

      <div className='flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center'>
        <div className='relative min-w-[200px] flex-1'>
          <IconSearch className='text-muted-foreground absolute top-2.5 left-3 size-4' />
          <Input
            aria-label='Buscar por descrição'
            placeholder='Buscar por descrição…'
            value={busca}
            onChange={(e) => {
              setBusca(e.target.value);
              setPagina(1);
            }}
            className='h-9 pl-9 text-xs'
          />
        </div>
        <Input
          aria-label='Mês'
          type='month'
          value={mes}
          disabled={todosOsMeses}
          onChange={(e) => {
            if (e.target.value) {
              setMes(e.target.value);
              setPagina(1);
            }
          }}
          className='h-9 w-40 text-xs'
        />
        <label className='flex items-center gap-1.5 text-xs'>
          <input
            type='checkbox'
            checked={todosOsMeses}
            onChange={(e) => {
              setTodosOsMeses(e.target.checked);
              setPagina(1);
            }}
          />
          Todos os meses
        </label>
        <select
          aria-label='Filtrar por projeto'
          value={projetoId}
          onChange={(e) => {
            setProjetoId(e.target.value);
            setPagina(1);
          }}
          className={CLASSE_SELECT}
        >
          <option value=''>Todos os projetos</option>
          {projetos.map((p) => (
            <option key={p.id} value={p.id}>
              {p.nome}
            </option>
          ))}
        </select>
      </div>

      {dados && !erro && (
        <p className='text-sm' aria-live='polite'>
          {dados.total} {dados.total === 1 ? 'lançamento' : 'lançamentos'} · total{' '}
          <strong className={`tabular-nums ${textos.cor}`}>{formatarBRL(totalFiltro ?? 0)}</strong>
        </p>
      )}

      {carregando && !dados ? (
        <div role='status' className='text-muted-foreground flex items-center gap-2 p-8 text-sm'>
          <IconLoader2 className='size-4 animate-spin' /> Carregando {textos.titulo.toLowerCase()}…
        </div>
      ) : erro ? (
        <Card className='border-destructive/30 bg-destructive/5'>
          <CardContent className='flex flex-col items-center gap-3 p-8 text-center'>
            <p className='text-sm font-medium'>{erro}</p>
            <Button variant='outline' size='sm' onClick={carregar}>
              Tentar novamente
            </Button>
          </CardContent>
        </Card>
      ) : dados && dados.itens.length === 0 ? (
        <Card className='border-dashed'>
          <CardContent className='text-muted-foreground p-10 text-center text-sm'>
            {textos.vazio}
          </CardContent>
        </Card>
      ) : dados ? (
        <div className='overflow-x-auto rounded-lg border'>
          <table className='w-full text-xs'>
            <thead className='bg-muted/40 text-muted-foreground text-left'>
              <tr>
                <th className='px-3 py-2 font-medium'>Data</th>
                <th className='px-3 py-2 font-medium'>Descrição</th>
                <th className='px-3 py-2 font-medium'>Projeto</th>
                <th className='px-3 py-2 text-right font-medium'>Valor</th>
                <th className='px-3 py-2 text-right font-medium'>Ações</th>
              </tr>
            </thead>
            <tbody>
              {dados.itens.map((l) => (
                <tr key={l.id} className='border-t'>
                  <td className='px-3 py-2.5 whitespace-nowrap tabular-nums'>
                    {formatarData(l.data)}
                  </td>
                  <td className='px-3 py-2.5'>{l.descricao}</td>
                  <td className='text-muted-foreground px-3 py-2.5'>{l.nome_projeto ?? '—'}</td>
                  <td className={`px-3 py-2.5 text-right font-medium tabular-nums ${textos.cor}`}>
                    {formatarBRL(l.valor_centavos)}
                  </td>
                  <td className='px-3 py-2.5 text-right whitespace-nowrap'>
                    <Button
                      variant='ghost'
                      size='sm'
                      aria-label={`Editar ${l.descricao}`}
                      onClick={() => {
                        setEditando(l);
                        setModalAberto(true);
                      }}
                    >
                      <IconEdit className='size-3.5' />
                    </Button>
                    <Button
                      variant='ghost'
                      size='sm'
                      aria-label={`Excluir ${l.descricao}`}
                      onClick={() => setExcluindo(l)}
                    >
                      <IconTrash className='text-destructive size-3.5' />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {dados && dados.paginas > 1 && (
        <div className='flex items-center justify-between text-xs'>
          <span>
            Página {dados.pagina} de {dados.paginas}
          </span>
          <div className='flex gap-2'>
            <Button
              variant='outline'
              size='sm'
              disabled={dados.pagina <= 1}
              onClick={() => setPagina((p) => p - 1)}
            >
              Anterior
            </Button>
            <Button
              variant='outline'
              size='sm'
              disabled={dados.pagina >= dados.paginas}
              onClick={() => setPagina((p) => p + 1)}
            >
              Próxima
            </Button>
          </div>
        </div>
      )}

      <ModalLancamento
        aberto={modalAberto}
        espacoId={espacoId}
        tipo={tipo}
        projetos={projetos}
        lancamento={editando}
        aoFechar={() => setModalAberto(false)}
        aoSalvar={carregar}
      />

      <AlertDialog open={excluindo !== null} onOpenChange={(open) => !open && setExcluindo(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Excluir {textos.singular}?</AlertDialogTitle>
            <AlertDialogDescription>
              “{excluindo?.descricao}” ({excluindo ? formatarBRL(excluindo.valor_centavos) : ''})
              será removida permanentemente e o saldo será recalculado. Esta ação não pode ser
              desfeita.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancelar</AlertDialogCancel>
            <AlertDialogAction onClick={() => void confirmarExclusao()}>Excluir</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
