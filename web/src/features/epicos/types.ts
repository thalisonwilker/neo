export type StatusEpico = 'planejamento' | 'em_andamento' | 'concluido' | 'cancelado';

export interface EpicoDTO {
  id: string;
  projeto_id: string;
  titulo: string;
  descricao: string | null;
  status: StatusEpico;
  data_inicio: string | null;
  data_alvo: string | null;
  percentual_conclusao: number;
  total_tarefas: number;
  tarefas_concluidas: number;
  criado_em: string;
  atualizado_em: string;
  nome_projeto?: string | null;
}

export interface CriarEpicoPayload {
  projeto_id: string;
  titulo: string;
  descricao?: string | null;
  status?: StatusEpico;
  data_inicio?: string | null;
  data_alvo?: string | null;
}

export interface EditarEpicoPayload {
  titulo?: string | null;
  descricao?: string | null;
  status?: StatusEpico | null;
  data_inicio?: string | null;
  data_alvo?: string | null;
}

export interface ParametrosListarEpicos {
  projetoId?: string;
  projeto_id?: string;
  status?: StatusEpico;
}
