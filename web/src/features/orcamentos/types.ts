export type TipoLancamento = 'receita' | 'despesa';

export interface LancamentoDTO {
  id: string;
  espaco_id: string;
  projeto_id: string | null;
  nome_projeto: string | null;
  tipo: TipoLancamento;
  valor_centavos: number;
  data: string;
  descricao: string;
  criado_em: string;
  atualizado_em: string;
}

export interface ListaLancamentosDTO {
  itens: LancamentoDTO[];
  total: number;
  pagina: number;
  tamanho_pagina: number;
  paginas: number;
  total_receitas_centavos: number;
  total_despesas_centavos: number;
}

export interface TotaisOrcamentoDTO {
  receitas_centavos: number;
  despesas_centavos: number;
  saldo_centavos: number;
}

export interface LinhaProjetoOrcamentoDTO {
  projeto_id: string | null;
  nome: string;
  status: string | null;
  mes: TotaisOrcamentoDTO;
  acumulado: TotaisOrcamentoDTO;
  planejado_centavos: number | null;
  percentual_consumido: number | null;
}

export interface PontoEvolucaoDTO extends TotaisOrcamentoDTO {
  mes: string;
}

export interface ResumoOrcamentoDTO {
  mes: string;
  no_mes: TotaisOrcamentoDTO;
  acumulado: TotaisOrcamentoDTO;
  por_projeto: LinhaProjetoOrcamentoDTO[];
  evolucao: PontoEvolucaoDTO[];
}

export interface LancamentoPayload {
  tipo: TipoLancamento;
  valor_centavos: number;
  data: string;
  descricao: string;
  projeto_id: string | null;
}

export interface ParametrosListarLancamentos {
  tipo?: TipoLancamento;
  projeto_id?: string;
  mes?: string;
  busca?: string;
  pagina?: number;
  tamanho_pagina?: number;
}

export interface ProjetoOrcamentoDTO {
  id: string;
  nome: string;
}
