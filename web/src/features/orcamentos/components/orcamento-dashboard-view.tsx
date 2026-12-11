'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useAuth } from '@/features/auth/session';
import { IconLoader2, IconWallet } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { obterResumoOrcamento } from '../api';
import { formatarBRL, mesAtual, rotuloDoMes } from '../moeda';
import type { ResumoOrcamentoDTO } from '../types';
import { CartoesTotais } from './cartoes-totais';
import { GraficoEvolucao } from './grafico-evolucao';
import { GuardaOrcamentos } from './guarda-orcamentos';

export function OrcamentoDashboardView({ espacoId }: { espacoId: string }) {
  return (
    <GuardaOrcamentos espacoId={espacoId} titulo='Orçamentos'>
      {() => <Conteudo espacoId={espacoId} />}
    </GuardaOrcamentos>
  );
}

function Conteudo({ espacoId }: { espacoId: string }) {
  const { getToken } = useAuth();
  const [mes, setMes] = useState(mesAtual());
  const [resumo, setResumo] = useState<ResumoOrcamentoDTO | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(true);

  const [recarga, setRecarga] = useState(0);

  useEffect(() => {
    let ativo = true;
    void (async () => {
      const res = await obterResumoOrcamento(await getToken(), espacoId, mes);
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
  }, [espacoId, getToken, mes, recarga]);

  const carregar = () => {
    setCarregando(true);
    setErro(null);
    setRecarga((n) => n + 1);
  };

  const base = `/dashboard/espacos/${espacoId}/orcamentos`;
  const maioresDespesas = (resumo?.por_projeto ?? [])
    .filter((l) => l.mes.despesas_centavos > 0)
    .toSorted((a, b) => b.mes.despesas_centavos - a.mes.despesas_centavos)
    .slice(0, 5);

  return (
    <>
      <div className='flex flex-col gap-3 border-b pb-4 sm:flex-row sm:items-center sm:justify-between'>
        <div className='space-y-1'>
          <h1 className='flex items-center gap-2 text-2xl font-bold tracking-tight'>
            <IconWallet className='text-primary size-6' />
            Orçamentos
          </h1>
          <p className='text-muted-foreground text-xs'>
            Receitas, despesas e saldo dos projetos do Espaço.
          </p>
        </div>
        <div className='flex items-center gap-2'>
          <label htmlFor='mes-resumo' className='text-muted-foreground text-xs'>
            Mês
          </label>
          <Input
            id='mes-resumo'
            type='month'
            value={mes}
            onChange={(e) => e.target.value && setMes(e.target.value)}
            className='h-9 w-40 text-xs'
          />
        </div>
      </div>

      {carregando && !resumo ? (
        <div role='status' className='text-muted-foreground flex items-center gap-2 p-8 text-sm'>
          <IconLoader2 className='size-4 animate-spin' /> Carregando orçamento…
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
          <section aria-label={`Resumo de ${rotuloDoMes(resumo.mes)}`} className='space-y-2'>
            <h2 className='text-sm font-semibold first-letter:uppercase'>
              {rotuloDoMes(resumo.mes)}
            </h2>
            <CartoesTotais
              rotulo='mês'
              receitasCentavos={resumo.no_mes.receitas_centavos}
              despesasCentavos={resumo.no_mes.despesas_centavos}
              saldoCentavos={resumo.no_mes.saldo_centavos}
            />
          </section>

          <section aria-label='Acumulado' className='space-y-2'>
            <h2 className='text-sm font-semibold'>Acumulado</h2>
            <CartoesTotais
              rotulo='acumulado'
              receitasCentavos={resumo.acumulado.receitas_centavos}
              despesasCentavos={resumo.acumulado.despesas_centavos}
              saldoCentavos={resumo.acumulado.saldo_centavos}
            />
          </section>

          <div className='grid gap-4 lg:grid-cols-2'>
            <Card>
              <CardHeader>
                <CardTitle className='text-sm'>Evolução</CardTitle>
              </CardHeader>
              <CardContent>
                <GraficoEvolucao pontos={resumo.evolucao} />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className='text-sm'>Maiores despesas do mês, por projeto</CardTitle>
              </CardHeader>
              <CardContent>
                {maioresDespesas.length === 0 ? (
                  <p className='text-muted-foreground text-sm'>Nenhuma despesa neste mês.</p>
                ) : (
                  <ul className='space-y-2'>
                    {maioresDespesas.map((l) => (
                      <li
                        key={l.projeto_id ?? 'sem-projeto'}
                        className='flex items-center justify-between text-sm'
                      >
                        <span className='truncate'>{l.nome}</span>
                        <span className='tabular-nums'>{formatarBRL(l.mes.despesas_centavos)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>

          <nav aria-label='Atalhos de orçamento' className='flex flex-wrap gap-2 text-sm'>
            <Link className='text-primary underline underline-offset-4' href={`${base}/receitas`}>
              Receitas
            </Link>
            <Link className='text-primary underline underline-offset-4' href={`${base}/despesas`}>
              Despesas
            </Link>
            <Link className='text-primary underline underline-offset-4' href={`${base}/saldo`}>
              Saldo por projeto
            </Link>
          </nav>
        </>
      ) : null}
    </>
  );
}
