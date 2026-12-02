import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';
import type {
  CriarTarefaPayload,
  EditarTarefaPayload,
  IndicadoresTarefasDTO,
  ListaTarefasDTO,
  ParametrosListarTarefas,
  ProjetoElegivelDTO,
  StatusTarefa,
  TarefaDTO
} from './types';

export type ResultadoApi<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; erro: ErroApiDTO };

async function lidarResposta<T>(res: Response): Promise<ResultadoApi<T>> {
  if (res.ok) {
    if (res.status === 204) {
      return { ok: true, status: 204, data: null as unknown as T };
    }
    const data = (await res.json()) as T;
    return { ok: true, status: res.status, data };
  }

  let erro: ErroApiDTO = {
    erro: 'erro_inesperado',
    mensagem: 'Ocorreu um erro ao processar a requisição.'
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
    // resposta nao e JSON
  }

  return { ok: false, status: res.status, erro };
}

function getHeaders(token: string | null, idempotencyKey?: string): HeadersInit {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (idempotencyKey) {
    headers['Idempotency-Key'] = idempotencyKey;
  }
  return headers;
}

export async function fetchTarefas(
  token: string | null,
  espacoId: string,
  params?: ParametrosListarTarefas
): Promise<ResultadoApi<ListaTarefasDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const query = new URLSearchParams();

  if (params?.projeto_id) query.set('projeto_id', params.projeto_id);
  if (params?.busca) query.set('busca', params.busca);
  if (params?.status) query.set('status', params.status);
  if (params?.prioridade) query.set('prioridade', params.prioridade);
  if (params?.ordenar_por) query.set('ordenar_por', params.ordenar_por);
  if (params?.ordem) query.set('ordem', params.ordem);
  if (params?.pagina) query.set('pagina', String(params.pagina));
  if (params?.tamanho_pagina) query.set('tamanho_pagina', String(params.tamanho_pagina));

  const qs = query.toString();
  const url = `${baseUrl}/v1/espacos/${espacoId}/tarefas${qs ? `?${qs}` : ''}`;

  const res = await fetch(url, {
    method: 'GET',
    headers: getHeaders(token)
  });

  return lidarResposta<ListaTarefasDTO>(res);
}

export async function fetchIndicadoresTarefas(
  token: string | null,
  espacoId: string,
  projetoId?: string
): Promise<ResultadoApi<IndicadoresTarefasDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const path = projetoId
    ? `${baseUrl}/v1/espacos/${espacoId}/projetos/${projetoId}/tarefas/indicadores`
    : `${baseUrl}/v1/espacos/${espacoId}/tarefas/indicadores`;

  const res = await fetch(path, {
    method: 'GET',
    headers: getHeaders(token)
  });

  return lidarResposta<IndicadoresTarefasDTO>(res);
}

export async function fetchProjetosElegiveis(
  token: string | null,
  espacoId: string
): Promise<ResultadoApi<ProjetoElegivelDTO[]>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/projetos-elegiveis`, {
    method: 'GET',
    headers: getHeaders(token)
  });

  return lidarResposta<ProjetoElegivelDTO[]>(res);
}

export async function criarTarefa(
  token: string | null,
  espacoId: string,
  payload: CriarTarefaPayload,
  chaveIdempotencia?: string
): Promise<ResultadoApi<TarefaDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas`, {
    method: 'POST',
    headers: getHeaders(token, chaveIdempotencia),
    body: JSON.stringify(payload)
  });

  return lidarResposta<TarefaDTO>(res);
}

export async function obterTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string
): Promise<ResultadoApi<TarefaDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/${tarefaId}`, {
    method: 'GET',
    headers: getHeaders(token)
  });

  return lidarResposta<TarefaDTO>(res);
}

export async function editarTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string,
  payload: EditarTarefaPayload
): Promise<ResultadoApi<TarefaDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/${tarefaId}`, {
    method: 'PUT',
    headers: getHeaders(token),
    body: JSON.stringify(payload)
  });

  return lidarResposta<TarefaDTO>(res);
}

export async function alterarStatusTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string,
  status: StatusTarefa
): Promise<ResultadoApi<TarefaDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/${tarefaId}/status`, {
    method: 'PATCH',
    headers: getHeaders(token),
    body: JSON.stringify({ status })
  });

  return lidarResposta<TarefaDTO>(res);
}

export async function transferirTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string,
  novoProjetoId: string
): Promise<ResultadoApi<TarefaDTO>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/${tarefaId}/transferir`, {
    method: 'PATCH',
    headers: getHeaders(token),
    body: JSON.stringify({ novo_projeto_id: novoProjetoId })
  });

  return lidarResposta<TarefaDTO>(res);
}

export async function excluirTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string
): Promise<ResultadoApi<null>> {
  const baseUrl = getNeoApiBaseUrl();
  const res = await fetch(`${baseUrl}/v1/espacos/${espacoId}/tarefas/${tarefaId}`, {
    method: 'DELETE',
    headers: getHeaders(token)
  });

  return lidarResposta<null>(res);
}
