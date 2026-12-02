import { Card, CardContent } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import { formatarBRL } from '../moeda';

interface CartoesTotaisProps {
  receitasCentavos: number;
  despesasCentavos: number;
  saldoCentavos: number;
  rotulo?: string;
}

/** Receitas, despesas e saldo em R$; o saldo negativo fica destacado em vermelho. */
export function CartoesTotais({
  receitasCentavos,
  despesasCentavos,
  saldoCentavos,
  rotulo
}: CartoesTotaisProps) {
  const itens = [
    { titulo: 'Receitas', valor: receitasCentavos, cor: 'text-emerald-500' },
    { titulo: 'Despesas', valor: despesasCentavos, cor: 'text-amber-500' },
    {
      titulo: 'Saldo',
      valor: saldoCentavos,
      cor: saldoCentavos < 0 ? 'text-destructive' : 'text-primary'
    }
  ];
  return (
    <ul
      aria-label={rotulo ? `Totais — ${rotulo}` : 'Totais'}
      className='grid grid-cols-1 gap-4 sm:grid-cols-3'
    >
      {itens.map((item) => (
        <li key={item.titulo}>
          <Card className='border-border/60 bg-card/60'>
            <CardContent className='p-4'>
              <p className='text-muted-foreground text-xs font-medium uppercase tracking-wider'>
                {item.titulo}
              </p>
              <p className={cn('mt-1 text-2xl font-bold tabular-nums', item.cor)}>
                {formatarBRL(item.valor)}
              </p>
            </CardContent>
          </Card>
        </li>
      ))}
    </ul>
  );
}
