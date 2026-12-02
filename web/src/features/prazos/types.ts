import type { TarefaDTO } from '@/features/tarefas/types';

export interface PrazosConsolidadosDTO {
  atrasadas: TarefaDTO[];
  vencem_hoje: TarefaDTO[];
  esta_semana: TarefaDTO[];
  proximos_30_dias: TarefaDTO[];
  total_com_prazo: number;
  total_atrasadas: number;
  total_hoje: number;
  total_semana: number;
}

export type FiltroPeriodoPrazo = 'todos' | 'atrasadas' | 'hoje' | 'semana' | '30_dias';

export interface ParametrosPrazos {
  projeto_id?: string;
  periodo?: string;
}
