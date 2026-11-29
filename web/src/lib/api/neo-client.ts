export type TipoEspaco = 'trabalho' | 'estudos' | 'hobbies' | 'pessoal';

export interface EspacoDTO {
  id: string;
  nome: string;
  tipo: TipoEspaco;
  criado_em: string;
  /** 0040: horas por semana dedicadas ao Espaço (1 a 168). */
  meta_semanal: number;
  /** 0040: quer que o Neo crie os agentes e skills sugeridos para o tipo. */
  agentes_sugeridos: boolean;
  /** 0044: contagem real de projetos ativos (planejamento, em_andamento, pausado). */
  projetos_ativos?: number;
}

export interface UsuarioDTO {
  id: string;
  email: string;
  nome_exibicao: string | null;
  primeiro_acesso_concluido: boolean;
  espacos: EspacoDTO[];
}

export interface ErroApiDTO {
  erro: string;
  mensagem: string;
  campo?: string;
}

export type ResultadoMe =
  | { ok: true; status: 200; usuario: UsuarioDTO }
  | { ok: false; status: 401; erro: ErroApiDTO }
  | { ok: false; status: 403; erro: ErroApiDTO }
  | { ok: false; status: 500 | 503; erro: ErroApiDTO };

export type ResultadoPrimeiroAcesso =
  | { ok: true; status: 201; usuario: UsuarioDTO }
  | { ok: false; status: 401 | 403 | 409 | 422 | 500 | 503; erro: ErroApiDTO };

export interface PrimeiroAcessoPayload {
  nome_exibicao: string;
  espaco: {
    nome: string;
    tipo: TipoEspaco;
  };
}

/** 0040: corpo de `POST /v1/espacos`. */
export interface CriarEspacoPayload {
  nome: string;
  tipo: TipoEspaco;
  meta_semanal: number;
  agentes_sugeridos: boolean;
}

export type ResultadoCriarEspaco =
  | { ok: true; status: 201; espaco: EspacoDTO }
  | { ok: false; status: 401 | 403 | 409 | 422 | 500 | 503; erro: ErroApiDTO };

const DEFAULT_API_URL = 'http://localhost:8000';
const ERRO_INDISPONIVEL: ErroApiDTO = {
  erro: 'api_indisponivel',
  mensagem: 'Não foi possível falar com o Neo agora'
};

export function getNeoApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_NEO_API_URL?.trim();
  const base = configured && configured.length > 0 ? configured : DEFAULT_API_URL;
  return base.replace(/\/+$/, '');
}

async function parseErroJson(res: Response): Promise<ErroApiDTO> {
  try {
    const data = (await res.json()) as Partial<ErroApiDTO>;
    if (typeof data.erro === 'string' && typeof data.mensagem === 'string') {
      return {
        erro: data.erro,
        mensagem: data.mensagem,
        ...(typeof data.campo === 'string' ? { campo: data.campo } : {})
      };
    }
  } catch {
    // Corpo nao JSON cai no erro padrao de indisponibilidade/status.
  }
  return res.status === 401
    ? { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    : ERRO_INDISPONIVEL;
}

export async function fetchMe(
  token: string | null,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoMe> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(`${getNeoApiBaseUrl()}/v1/me`, {
      method: 'GET',
      headers: { Authorization: `Bearer ${token}` },
      cache: 'no-store'
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const usuario = (await res.json()) as UsuarioDTO;
    return { ok: true, status: 200, usuario };
  }

  const erro = await parseErroJson(res);
  if (res.status === 401) return { ok: false, status: 401, erro };
  if (res.status === 403) return { ok: false, status: 403, erro };
  return { ok: false, status: res.status === 500 ? 500 : 503, erro };
}

export async function submitPrimeiroAcesso(
  token: string | null,
  payload: PrimeiroAcessoPayload,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoPrimeiroAcesso> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(`${getNeoApiBaseUrl()}/v1/primeiro-acesso`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 201) {
    const usuario = (await res.json()) as UsuarioDTO;
    return { ok: true, status: 201, usuario };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500 ||
    res.status === 503
  ) {
    return { ok: false, status: res.status, erro };
  }
  return { ok: false, status: 503, erro };
}

/** 0040 AC-10 e AC-11: cria um Espaço do Usuário autenticado. */
export async function criarEspaco(
  token: string | null,
  payload: CriarEspacoPayload,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoCriarEspaco> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(`${getNeoApiBaseUrl()}/v1/espacos`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 201) {
    const espaco = (await res.json()) as EspacoDTO;
    return { ok: true, status: 201, espaco };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500
  ) {
    return { ok: false, status: res.status, erro };
  }
  return { ok: false, status: 503, erro };
}

export type TipoProjeto =
  | 'desenvolvimento_software'
  | 'comercial'
  | 'operacional'
  | 'pesquisa'
  | 'marketing'
  | 'personalizado';

export type CicloVidaProjeto = 'prazo_definido' | 'evolucao_continua';

export type StatusProjeto =
  | 'planejamento'
  | 'em_andamento'
  | 'pausado'
  | 'concluido'
  | 'cancelado'
  | 'arquivado';

export type PrioridadeProjeto = 'baixa' | 'normal' | 'alta' | 'urgente';

export type MetodologiaProjeto = 'kanban' | 'scrum' | 'lista_tarefas' | 'personalizada';

export interface PreferenciasRecursosProjeto {
  tarefas: boolean;
  epicos: boolean;
  roadmap: boolean;
  controle_horas: boolean;
  documentacao: boolean;
  controle_financeiro: boolean;
  git_deploys: boolean;
  agentes_skills: boolean;
  workflows_automacoes: boolean;
}

export interface ConfiguracaoProjetoDTO extends PreferenciasRecursosProjeto {
  projeto_id: string;
  criado_em: string;
  atualizado_em: string;
}

export interface ProjetoDTO {
  id: string;
  espaco_id: string;
  criado_por_usuario_id: string;
  nome: string;
  descricao: string | null;
  objetivo: string | null;
  tipo: TipoProjeto;
  ciclo_vida: CicloVidaProjeto;
  status: StatusProjeto;
  prioridade: PrioridadeProjeto;
  metodologia: MetodologiaProjeto;
  data_inicio: string | null;
  prazo_final: string | null;
  data_encerramento: string | null;
  estimativa_horas: number | null;
  meta_semanal_horas: number | null;
  criado_em: string;
  atualizado_em: string;
  configuracao: ConfiguracaoProjetoDTO;
}

export interface CriarProjetoPayload {
  nome: string;
  descricao?: string | null;
  objetivo?: string | null;
  tipo?: TipoProjeto;
  ciclo_vida?: CicloVidaProjeto;
  prioridade?: PrioridadeProjeto;
  metodologia?: MetodologiaProjeto;
  data_inicio?: string | null;
  prazo_final?: string | null;
  estimativa_horas?: number | null;
  meta_semanal_horas?: number | null;
  configuracao?: PreferenciasRecursosProjeto;
}

export type CampoOrdenacaoProjeto = 'atualizado_em' | 'criado_em' | 'nome';
export type DirecaoOrdenacao = 'asc' | 'desc';

export interface ParametrosListarProjetos {
  busca?: string;
  status?: StatusProjeto;
  tipo?: TipoProjeto;
  ordenar_por?: CampoOrdenacaoProjeto;
  ordem?: DirecaoOrdenacao;
  pagina?: number;
  tamanho_pagina?: number;
}

export interface ListaProjetosDTO {
  itens: ProjetoDTO[];
  total_geral: number;
  total_filtrado: number;
  total_ativos: number;
  pagina: number;
  tamanho_pagina: number;
  total_paginas: number;
}

export type ResultadoListarProjetos =
  | { ok: true; status: 200; lista: ListaProjetosDTO }
  | { ok: false; status: 401 | 403 | 404 | 409 | 422 | 500 | 503; erro: ErroApiDTO };

export type ResultadoCriarProjeto =
  | { ok: true; status: 201 | 200; projeto: ProjetoDTO }
  | { ok: false; status: 401 | 403 | 404 | 409 | 422 | 500 | 503; erro: ErroApiDTO };

export type ResultadoProjeto =
  | { ok: true; status: 200; projeto: ProjetoDTO }
  | { ok: false; status: 401 | 403 | 404 | 500 | 503; erro: ErroApiDTO };

export type ResultadoConfiguracaoProjeto =
  | { ok: true; status: 200; configuracao: ConfiguracaoProjetoDTO }
  | { ok: false; status: 401 | 403 | 404 | 500 | 503; erro: ErroApiDTO };

/** 0044 AC-5: cria um Projeto e sua configuracao em transacao unica com suporte a Idempotency-Key. */
export async function criarProjeto(
  token: string | null,
  espacoId: string,
  payload: CriarProjetoPayload,
  idempotencyKey?: string,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoCriarProjeto> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(`${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
        ...(idempotencyKey ? { 'Idempotency-Key': idempotencyKey } : {})
      },
      body: JSON.stringify(payload)
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 201 || res.status === 200) {
    const projeto = (await res.json()) as ProjetoDTO;
    return { ok: true, status: res.status, projeto };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 404 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500
  ) {
    return { ok: false, status: res.status, erro };
  }
  return { ok: false, status: 503, erro };
}

/** 0044 AC-5 / AC-7: recupera um Projeto especifico de um Espaco autorizado. */
export async function fetchProjeto(
  token: string | null,
  espacoId: string,
  projetoId: string,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoProjeto> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(`${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos/${projetoId}`, {
      method: 'GET',
      headers: { Authorization: `Bearer ${token}` },
      cache: 'no-store'
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const projeto = (await res.json()) as ProjetoDTO;
    return { ok: true, status: 200, projeto };
  }

  const erro = await parseErroJson(res);
  if (res.status === 401 || res.status === 403 || res.status === 404 || res.status === 500) {
    return { ok: false, status: res.status, erro };
  }
  return { ok: false, status: 503, erro };
}

/** 0044 AC-5: recupera a configuracao modular de um Projeto. */
export async function fetchConfiguracaoProjeto(
  token: string | null,
  espacoId: string,
  projetoId: string,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoConfiguracaoProjeto> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  let res: Response;
  try {
    res = await fetchImpl(
      `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos/${projetoId}/configuracao`,
      {
        method: 'GET',
        headers: { Authorization: `Bearer ${token}` },
        cache: 'no-store'
      }
    );
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const configuracao = (await res.json()) as ConfiguracaoProjetoDTO;
    return { ok: true, status: 200, configuracao };
  }

  const erro = await parseErroJson(res);
  if (res.status === 401 || res.status === 403 || res.status === 404 || res.status === 500) {
    return { ok: false, status: res.status, erro };
  }
  return { ok: false, status: 503, erro };
}

/** 0045 AC-2, AC-3, AC-4, AC-7: consulta lista paginada de projetos com filtros e contadores. */
export async function fetchProjetos(
  token: string | null,
  espacoId: string,
  params?: ParametrosListarProjetos,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoListarProjetos> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  const searchParams = new URLSearchParams();
  if (params?.busca) searchParams.set('busca', params.busca);
  if (params?.status) searchParams.set('status', params.status);
  if (params?.tipo) searchParams.set('tipo', params.tipo);
  if (params?.ordenar_por) searchParams.set('ordenar_por', params.ordenar_por);
  if (params?.ordem) searchParams.set('ordem', params.ordem);
  if (params?.pagina) searchParams.set('pagina', String(params.pagina));
  if (params?.tamanho_pagina) searchParams.set('tamanho_pagina', String(params.tamanho_pagina));

  const qs = searchParams.toString();
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos${qs ? `?${qs}` : ''}`;

  let res: Response;
  try {
    res = await fetchImpl(url, {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`
      },
      cache: 'no-store'
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const lista = (await res.json()) as ListaProjetosDTO;
    return { ok: true, status: 200, lista };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 404 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500
  ) {
    return { ok: false, status: res.status, erro };
  }

  return { ok: false, status: 503, erro };
}

export type PoliticaCargaHoraria = 'livre' | 'alerta' | 'restritiva';

export interface PadroesNovosProjetosDTO {
  tipo: TipoProjeto;
  ciclo_vida: CicloVidaProjeto;
  metodologia: MetodologiaProjeto;
  prioridade: PrioridadeProjeto;
}

export interface PoliticaAlertasPrazoDTO {
  ativo: boolean;
  dias_antecedencia: number;
  alerta_prazo_proximo: boolean;
  alerta_prazo_vencido: boolean;
}

export interface PoliticaVisibilidadeListagemDTO {
  status_padrao: StatusProjeto[];
}

export interface PoliticaArquivamentoDTO {
  ativo: boolean;
  dias_apos_conclusao: number | null;
  dias_apos_cancelamento: number | null;
  dias_inatividade: number | null;
}

export interface BalancoCargaHorariaDTO {
  meta_semanal_espaco: number;
  horas_alocadas_projetos: number;
  horas_disponiveis: number;
  percentual_comprometimento: number;
  em_sobrecarga: boolean;
  projetos_continuos_sem_meta: number;
  politica: PoliticaCargaHoraria;
}

export interface ConfiguracaoModuloProjetosDTO {
  espaco_id: string;
  padroes: PadroesNovosProjetosDTO;
  recursos_padrao: PreferenciasRecursosProjeto;
  politica_carga_horaria: PoliticaCargaHoraria;
  alertas: PoliticaAlertasPrazoDTO;
  visibilidade: PoliticaVisibilidadeListagemDTO;
  arquivamento: PoliticaArquivamentoDTO;
  balanco_carga_horaria: BalancoCargaHorariaDTO;
  criado_em: string;
  atualizado_em: string;
}

export interface AtualizarConfiguracaoModuloProjetosPayload {
  padroes: PadroesNovosProjetosDTO;
  recursos_padrao: PreferenciasRecursosProjeto;
  politica_carga_horaria: PoliticaCargaHoraria;
  alertas: PoliticaAlertasPrazoDTO;
  visibilidade: PoliticaVisibilidadeListagemDTO;
  arquivamento: PoliticaArquivamentoDTO;
}

export type ResultadoObterConfiguracaoProjetos =
  | { ok: true; status: 200; configuracao: ConfiguracaoModuloProjetosDTO }
  | { ok: false; status: number; erro: ErroApiDTO };

export type ResultadoAtualizarConfiguracaoProjetos =
  | { ok: true; status: 200; configuracao: ConfiguracaoModuloProjetosDTO }
  | { ok: false; status: number; erro: ErroApiDTO };

/** 0046 AC-1, AC-4, AC-9: consulta configuracao global e balanco de carga horaria do modulo Projetos. */
export async function fetchConfiguracaoProjetosEspaco(
  token: string | null,
  espacoId: string,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoObterConfiguracaoProjetos> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos/configuracoes`;

  let res: Response;
  try {
    res = await fetchImpl(url, {
      method: 'GET',
      headers: {
        Authorization: `Bearer ${token}`
      },
      cache: 'no-store'
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const configuracao = (await res.json()) as ConfiguracaoModuloProjetosDTO;
    return { ok: true, status: 200, configuracao };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 404 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500
  ) {
    return { ok: false, status: res.status, erro };
  }

  return { ok: false, status: 503, erro };
}

/** 0046 AC-2, AC-3, AC-6, AC-7, AC-8: atualiza configuracao global do modulo Projetos. */
export async function atualizarConfiguracaoProjetosEspaco(
  token: string | null,
  espacoId: string,
  payload: AtualizarConfiguracaoModuloProjetosPayload,
  fetchImpl: typeof fetch = fetch
): Promise<ResultadoAtualizarConfiguracaoProjetos> {
  if (!token) {
    return {
      ok: false,
      status: 401,
      erro: { erro: 'token_invalido', mensagem: 'Sessão inválida ou expirada.' }
    };
  }

  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/projetos/configuracoes`;

  let res: Response;
  try {
    res = await fetchImpl(url, {
      method: 'PUT',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    });
  } catch {
    return { ok: false, status: 503, erro: ERRO_INDISPONIVEL };
  }

  if (res.status === 200) {
    const configuracao = (await res.json()) as ConfiguracaoModuloProjetosDTO;
    return { ok: true, status: 200, configuracao };
  }

  const erro = await parseErroJson(res);
  if (
    res.status === 401 ||
    res.status === 403 ||
    res.status === 404 ||
    res.status === 409 ||
    res.status === 422 ||
    res.status === 500
  ) {
    return { ok: false, status: res.status, erro };
  }

  return { ok: false, status: 503, erro };
}
