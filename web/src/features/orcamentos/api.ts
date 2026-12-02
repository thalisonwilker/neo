import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';
import type {
  LancamentoDTO,
  LancamentoPayload,
  ListaLancamentosDTO,
  ParametrosListarLancamentos,
  ResumoOrcamentoDTO
} from './types';

export type ResultadoApi<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; erro: ErroApiDTO };

async function chamar<T>(
  token: string | null,
  caminho: string,
  init: { method: string; body?: unknown }
): Promise<ResultadoApi<T>> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;
  try {
    const res = await fetch(`${getNeoApiBaseUrl()}${caminho}`, {
      method: init.method,
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body)
    });
    if (res.ok) {
      const data = res.status === 204 ? (null as T) : ((await res.json()) as T);
      return { ok: true, status: res.status, data };
    }
    let erro: ErroApiDTO = {
      erro: 'erro_inesperado',
      mensagem: 'Ocorreu um erro ao processar a requisição de orçamentos.'
    };
    try {
      const json = await res.json();
      if (json && typeof json === 'object') {
        erro = {
          erro: json.erro || 'erro_api',
          mensagem: json.mensagem || json.detail || erro.mensagem,
          campo: json.campo
        };
      }
    } catch {
      // resposta sem corpo JSON
    }
    return { ok: false, status: res.status, erro };
  } catch (err) {
    return {
      ok: false,
      status: 0,
      erro: {
        erro: 'erro_rede',
        mensagem: (err as Error).message || 'Falha de conexão com a API.'
      }
    };
  }
}

const base = (espacoId: string) => `/v1/espacos/${espacoId}`;

export function obterResumoOrcamento(token: string | null, espacoId: string, mes?: string) {
  const qs = mes ? `?mes=${encodeURIComponent(mes)}` : '';
  return chamar<ResumoOrcamentoDTO>(token, `${base(espacoId)}/orcamento/resumo${qs}`, {
    method: 'GET'
  });
}

export function listarLancamentos(
  token: string | null,
  espacoId: string,
  params: ParametrosListarLancamentos = {}
) {
  const query = new URLSearchParams();
  for (const [chave, valor] of Object.entries(params)) {
    if (valor !== undefined && valor !== '') query.set(chave, String(valor));
  }
  const qs = query.toString() ? `?${query.toString()}` : '';
  return chamar<ListaLancamentosDTO>(token, `${base(espacoId)}/lancamentos${qs}`, {
    method: 'GET'
  });
}

export function criarLancamento(
  token: string | null,
  espacoId: string,
  payload: LancamentoPayload
) {
  return chamar<LancamentoDTO>(token, `${base(espacoId)}/lancamentos`, {
    method: 'POST',
    body: payload
  });
}

export function editarLancamento(
  token: string | null,
  espacoId: string,
  lancamentoId: string,
  payload: LancamentoPayload
) {
  return chamar<LancamentoDTO>(token, `${base(espacoId)}/lancamentos/${lancamentoId}`, {
    method: 'PUT',
    body: payload
  });
}

export function excluirLancamento(token: string | null, espacoId: string, lancamentoId: string) {
  return chamar<null>(token, `${base(espacoId)}/lancamentos/${lancamentoId}`, {
    method: 'DELETE'
  });
}

export function definirTetoProjeto(
  token: string | null,
  espacoId: string,
  projetoId: string,
  valorPlanejadoCentavos: number | null
) {
  return chamar<{ projeto_id: string; valor_planejado_centavos: number | null }>(
    token,
    `${base(espacoId)}/projetos/${projetoId}/orcamento`,
    { method: 'PUT', body: { valor_planejado_centavos: valorPlanejadoCentavos } }
  );
}
