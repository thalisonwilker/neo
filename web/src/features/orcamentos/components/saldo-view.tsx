'use client';

import { useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconLoader2, IconPencil } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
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
import { cn } from '@/lib/utils';
import { definirTetoProjeto, obterResumoOrcamento } from '../api';
import { centavosParaEntrada, converterParaCentavos, formatarBRL } from '../moeda';
import type { LinhaProjetoOrcamentoDTO, ResumoOrcamentoDTO } from '../types';
import { CartoesTotais } from './cartoes-totais';
import { GraficoEvolucao } from './grafico-evolucao';
import { GuardaOrcamentos } from './guarda-orcamentos';

export function SaldoView({ espacoId }: { espacoId: string }) {
  return (
    <GuardaOrcamentos espacoId={espacoId} titulo='Saldo'>
      {() => <Conteudo espacoId={espacoId} />}
    </GuardaOrcamentos>
  );
}

function BarraConsumo({ percentual }: { percentual: number }) {
  const largura = Math.min(100, percentual);
  const cor =
    percentual > 100 ? 'bg-destructive' : percentual >= 80 ? 'bg-amber-500' : 'bg-primary';
  return (
    <div
      role='progressbar'
      aria-valuenow={Math.round(percentual)}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label='Teto consumido'
      className='bg-muted h-1.5 w-full overflow-hidden rounded-full'
    >
      <div className={cn('h-full rounded-full', cor)} style={{ width: `${largura}%` }} />
    </div>
  );
}

function Conteudo({ espacoId }: { espacoId: string }) {
  const { getToken } = useAuth();
  const [resumo, setResumo] = useState<ResumoOrcamentoDTO | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [editando, setEditando] = useState<LinhaProjetoOrcamentoDTO | null>(null);
  const [valorTeto, setValorTeto] = useState('');
  const [erroTeto, setErroTeto] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let ativo = true;
    void (async () => {
      const res = await obterResumoOrcamento(await getToken(), espacoId);
      if (!ativo) return;
      if (res.ok) {
        setResumo(res.data);
        setErro(null);
      } else {
        setErro(res.erro.mensagem);
      }
      setCarregando(false);
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, recarga]);

  const carregar = () => {
    setCarregando(true);
    setErro(null);
    setRecarga((n) => n + 1);
  };

  const abrirTeto = (linha: LinhaProjetoOrcamentoDTO) => {
    setEditando(linha);
    setErroTeto(null);
    setValorTeto(linha.planejado_centavos ? centavosParaEntrada(linha.planejado_centavos) : '');
  };

  const salvarTeto = async (remover: boolean) => {
    if (!editando?.projeto_id) return;
    let centavos: number | null = null;
    if (!remover) {
      centavos = converterParaCentavos(valorTeto);
      if (centavos === null) {
        setErroTeto('Informe um valor maior que zero, por exemplo 50.000,00.');
        return;
      }
    }
    setSalvando(true);
    const res = await definirTetoProjeto(await getToken(), espacoId, editando.projeto_id, centavos);
    setSalvando(false);
    if (res.ok) {
      setEditando(null);
      carregar();
    } else {
      setErroTeto(res.erro.mensagem);
    }
  };

  return (
    <>
      <div className='space-y-1 border-b pb-4'>
        <h1 className='text-2xl font-bold tracking-tight'>Saldo</h1>
        <p className='text-muted-foreground text-xs'>
          Saldo acumulado por projeto (receitas − despesas) e teto planejado.
        </p>
      </div>

      {carregando && !resumo ? (
        <div role='status' className='text-muted-foreground flex items-center gap-2 p-8 text-sm'>
          <IconLoader2 className='size-4 animate-spin' /> Carregando saldo…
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
      ) : resumo ? (
        <>
          <CartoesTotais
            rotulo='acumulado'
            receitasCentavos={resumo.acumulado.receitas_centavos}
            despesasCentavos={resumo.acumulado.despesas_centavos}
            saldoCentavos={resumo.acumulado.saldo_centavos}
          />

          {resumo.por_projeto.length === 0 ? (
            <Card className='border-dashed'>
              <CardContent className='text-muted-foreground p-10 text-center text-sm'>
                Nenhum projeto ou lançamento ainda. Crie um projeto e registre receitas e despesas.
              </CardContent>
            </Card>
          ) : (
            <div className='overflow-x-auto rounded-lg border'>
              <table className='w-full text-xs'>
                <thead className='bg-muted/40 text-muted-foreground text-left'>
                  <tr>
                    <th className='px-3 py-2 font-medium'>Projeto</th>
                    <th className='px-3 py-2 text-right font-medium'>Receitas</th>
                    <th className='px-3 py-2 text-right font-medium'>Despesas</th>
                    <th className='px-3 py-2 text-right font-medium'>Saldo</th>
                    <th className='px-3 py-2 font-medium'>Teto planejado</th>
                  </tr>
                </thead>
                <tbody>
                  {resumo.por_projeto.map((l) => (
                    <tr key={l.projeto_id ?? 'sem-projeto'} className='border-t align-top'>
                      <td className='px-3 py-2.5 font-medium'>{l.nome}</td>
                      <td className='px-3 py-2.5 text-right tabular-nums'>
                        {formatarBRL(l.acumulado.receitas_centavos)}
                      </td>
                      <td className='px-3 py-2.5 text-right tabular-nums'>
                        {formatarBRL(l.acumulado.despesas_centavos)}
                      </td>
                      <td
                        className={cn(
                          'px-3 py-2.5 text-right font-medium tabular-nums',
                          l.acumulado.saldo_centavos < 0 && 'text-destructive'
                        )}
                      >
                        {formatarBRL(l.acumulado.saldo_centavos)}
                      </td>
                      <td className='min-w-[200px] px-3 py-2.5'>
                        {l.projeto_id === null ? (
                          <span className='text-muted-foreground'>—</span>
                        ) : (
                          <div className='space-y-1.5'>
                            <div className='flex items-center justify-between gap-2'>
                              <span className='tabular-nums'>
                                {l.planejado_centavos
                                  ? formatarBRL(l.planejado_centavos)
                                  : 'Sem teto'}
                              </span>
                              <Button
                                variant='ghost'
                                size='sm'
                                aria-label={`Definir teto de ${l.nome}`}
                                onClick={() => abrirTeto(l)}
                              >
                                <IconPencil className='size-3.5' />
                              </Button>
                            </div>
                            {l.percentual_consumido !== null && (
                              <>
                                <BarraConsumo percentual={l.percentual_consumido} />
                                <p
                                  className={cn(
                                    'text-[11px]',
                                    l.percentual_consumido > 100
                                      ? 'text-destructive'
                                      : 'text-muted-foreground'
                                  )}
                                >
                                  {l.percentual_consumido.toLocaleString('pt-BR')}% do teto
                                  consumido
                                </p>
                              </>
                            )}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <Card>
            <CardHeader>
              <CardTitle className='text-sm'>Evolução mensal</CardTitle>
            </CardHeader>
            <CardContent>
              <GraficoEvolucao pontos={resumo.evolucao} />
            </CardContent>
          </Card>
        </>
      ) : null}

      <Dialog open={editando !== null} onOpenChange={(open) => !open && setEditando(null)}>
        <DialogContent className='max-w-sm'>
          <DialogHeader>
            <DialogTitle>Teto de {editando?.nome}</DialogTitle>
            <DialogDescription>
              O teto é comparado com as despesas acumuladas do projeto.
            </DialogDescription>
          </DialogHeader>
          {erroTeto && (
            <p role='alert' className='text-destructive text-xs'>
              {erroTeto}
            </p>
          )}
          <div className='space-y-1.5'>
            <Label htmlFor='teto-valor' className='text-xs font-medium'>
              Valor planejado (R$)
            </Label>
            <Input
              id='teto-valor'
              inputMode='decimal'
              placeholder='0,00'
              value={valorTeto}
              onChange={(e) => setValorTeto(e.target.value)}
              className='h-9 text-xs'
            />
          </div>
          <DialogFooter>
            {editando?.planejado_centavos ? (
              <Button
                variant='outline'
                size='sm'
                disabled={salvando}
                onClick={() => void salvarTeto(true)}
              >
                Remover teto
              </Button>
            ) : null}
            <Button size='sm' disabled={salvando} onClick={() => void salvarTeto(false)}>
              Salvar teto
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
