export type StatusReuniao = 'agendada' | 'realizada' | 'cancelada';

export interface ReuniaoDTO {
  id: string;
  espaco_id: string;
  projeto_id: string | null;
  criado_por_usuario_id: string;
  titulo: string;
  data_inicio: string;
  data_fim: string;
  link_url: string | null;
  pauta: string | null;
  status: StatusReuniao;
  criado_em: string;
  atualizado_em: string;
  nome_projeto?: string | null;
}

export interface CriarReuniaoPayload {
  titulo: string;
  data_inicio: string;
  data_fim?: string | null;
  projeto_id?: string | null;
  link_url?: string | null;
  pauta?: string | null;
  status?: StatusReuniao;
}

export interface EditarReuniaoPayload {
  titulo?: string;
  data_inicio?: string;
  data_fim?: string | null;
  projeto_id?: string | null;
  link_url?: string | null;
  pauta?: string | null;
  status?: StatusReuniao;
}

export interface ParametrosListarReunioes {
  status?: StatusReuniao;
  projetoId?: string;
  projeto_id?: string;
}
