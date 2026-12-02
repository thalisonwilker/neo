import type { PrioridadeTarefa, StatusTarefa, CampoOrdenacaoTarefa } from './types';

export const ROTULO_STATUS_TAREFA: Record<StatusTarefa, string> = {
  pendente: 'Pendente',
  em_andamento: 'Em andamento',
  bloqueada: 'Bloqueada',
  concluida: 'Concluída',
  cancelada: 'Cancelada'
};

export const VARIANTE_STATUS_TAREFA: Record<
  StatusTarefa,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  pendente: 'outline',
  em_andamento: 'secondary',
  bloqueada: 'destructive',
  concluida: 'default',
  cancelada: 'outline'
};

export const COR_STATUS_TAREFA: Record<StatusTarefa, string> = {
  pendente: 'text-amber-500 border-amber-500/40 bg-amber-500/10',
  em_andamento: 'text-sky-500 border-sky-500/40 bg-sky-500/10',
  bloqueada: 'text-rose-500 border-rose-500/40 bg-rose-500/10',
  concluida: 'text-emerald-500 border-emerald-500/40 bg-emerald-500/10',
  cancelada: 'text-muted-foreground border-muted/40 bg-muted/10'
};

export const ROTULO_PRIORIDADE_TAREFA: Record<PrioridadeTarefa, string> = {
  baixa: 'Baixa',
  normal: 'Normal',
  alta: 'Alta',
  urgente: 'Urgente'
};

export const VARIANTE_PRIORIDADE_TAREFA: Record<
  PrioridadeTarefa,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  baixa: 'outline',
  normal: 'secondary',
  alta: 'default',
  urgente: 'destructive'
};

export const OPCOES_ORDENACAO_TAREFA: readonly {
  valor: CampoOrdenacaoTarefa;
  rotulo: string;
}[] = [
  { valor: 'criado_em', rotulo: 'Mais recentes' },
  { valor: 'prazo_final', rotulo: 'Prazo' },
  { valor: 'prioridade', rotulo: 'Prioridade' },
  { valor: 'titulo', rotulo: 'Título (A-Z)' }
];

export function formatarDataTarefa(isoOuData: string | null | undefined): string {
  if (!isoOuData) return '—';
  const data = isoOuData.includes('T') ? isoOuData.split('T')[0] : isoOuData;
  const partes = data.split('-');
  if (partes.length === 3) {
    return `${partes[2]}/${partes[1]}/${partes[0]}`;
  }
  return data;
}

export function formatarHorasTarefa(horas: number | null | undefined): string {
  if (horas === null || horas === undefined) return '—';
  return `${Number(horas).toFixed(1)}h`;
}

export function dataHojeIsoSP(): string {
  const agora = new Date();
  const formatador = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Sao_Paulo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit'
  });
  return formatador.format(agora);
}

export function isTarefaAtrasada(
  prazoFinal: string | null | undefined,
  status: StatusTarefa
): boolean {
  if (!prazoFinal) return false;
  if (status === 'concluida' || status === 'cancelada') return false;
  const hoje = dataHojeIsoSP();
  const prazo = prazoFinal.includes('T') ? prazoFinal.split('T')[0] : prazoFinal;
  return prazo < hoje;
}
