export type StatusTarefa = 'pendente' | 'em_andamento' | 'bloqueada' | 'concluida' | 'cancelada';

export type PrioridadeTarefa = 'baixa' | 'normal' | 'alta' | 'urgente';

export type CampoOrdenacaoTarefa = 'criado_em' | 'prazo_final' | 'prioridade' | 'titulo';

export type DirecaoOrdenacao = 'asc' | 'desc';

export interface TarefaDTO {
  id: string;
  projeto_id: string | null;
  criado_por_usuario_id: string;
  titulo: string;
  descricao: string | null;
  status: StatusTarefa;
  prioridade: PrioridadeTarefa;
  data_inicio: string | null;
  prazo_final: string | null;
  estimativa_horas: number | null;
  concluido_em: string | null;
  criado_em: string;
  atualizado_em: string;
  nome_projeto?: string | null;
  atrasada?: boolean;
  epico_id?: string | null;
  nome_epico?: string | null;
}

export interface IndicadoresTarefasDTO {
  total: number;
  pendentes: number;
  em_andamento: number;
  bloqueadas: number;
  concluidas: number;
  canceladas: number;
  atrasadas: number;
  percentual_conclusao: number;
}

export interface ListaTarefasDTO {
  itens: TarefaDTO[];
  total: number;
  pagina: number;
  tamanho_pagina: number;
  paginas: number;
  indicadores: IndicadoresTarefasDTO;
}

export interface ProjetoElegivelDTO {
  id: string;
  nome: string;
  status: string;
  recurso_tarefas_habilitado: boolean;
}

export interface CriarTarefaPayload {
  projeto_id?: string | null;
  titulo: string;
  descricao?: string | null;
  prioridade?: PrioridadeTarefa;
  status?: StatusTarefa;
  data_inicio?: string | null;
  prazo_final?: string | null;
  estimativa_horas?: number | null;
  epico_id?: string | null;
}

export interface EditarTarefaPayload {
  titulo: string;
  descricao?: string | null;
  prioridade: PrioridadeTarefa;
  status: StatusTarefa;
  data_inicio?: string | null;
  prazo_final?: string | null;
  estimativa_horas?: number | null;
  epico_id?: string | null;
}

export interface ParametrosListarTarefas {
  projeto_id?: string;
  busca?: string;
  status?: StatusTarefa;
  prioridade?: PrioridadeTarefa;
  ordenar_por?: CampoOrdenacaoTarefa;
  ordem?: DirecaoOrdenacao;
  pagina?: number;
  tamanho_pagina?: number;
}
