import { cn } from '@/lib/utils';
import { formatarBRL, rotuloCurtoDoMes } from '../moeda';
import type { PontoEvolucaoDTO } from '../types';

/** Barras de receitas e despesas por mês (CSS puro, com saldo em texto para leitores de tela). */
export function GraficoEvolucao({ pontos }: { pontos: PontoEvolucaoDTO[] }) {
  const maximo = Math.max(1, ...pontos.flatMap((p) => [p.receitas_centavos, p.despesas_centavos]));
  return (
    <figure aria-label='Evolução dos últimos 6 meses' className='space-y-3'>
      <div className='flex h-40 items-end gap-3'>
        {pontos.map((p) => (
          <div key={p.mes} className='flex h-full flex-1 flex-col justify-end gap-1'>
            <div className='flex flex-1 items-end justify-center gap-1'>
              <div
                title={`Receitas ${formatarBRL(p.receitas_centavos)}`}
                className='w-3 rounded-t bg-emerald-500/80'
                style={{ height: `${(p.receitas_centavos / maximo) * 100}%` }}
              />
              <div
                title={`Despesas ${formatarBRL(p.despesas_centavos)}`}
                className='w-3 rounded-t bg-amber-500/80'
                style={{ height: `${(p.despesas_centavos / maximo) * 100}%` }}
              />
            </div>
            <span className='text-muted-foreground text-center text-[11px]'>
              {rotuloCurtoDoMes(p.mes)}
            </span>
            <span
              className={cn(
                'text-center text-[11px] tabular-nums',
                p.saldo_centavos < 0 ? 'text-destructive' : 'text-foreground'
              )}
            >
              {formatarBRL(p.saldo_centavos)}
            </span>
          </div>
        ))}
      </div>
      <figcaption className='text-muted-foreground flex gap-4 text-xs'>
        <span className='flex items-center gap-1.5'>
          <span className='size-2 rounded-sm bg-emerald-500/80' /> Receitas
        </span>
        <span className='flex items-center gap-1.5'>
          <span className='size-2 rounded-sm bg-amber-500/80' /> Despesas
        </span>
      </figcaption>
    </figure>
  );
}
