import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';
import type {
  CriarEpicoPayload,
  EditarEpicoPayload,
  EpicoDTO,
  ParametrosListarEpicos,
  StatusEpico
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
    mensagem: 'Ocorreu um erro ao processar a requisição de épicos.'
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
    // resposta não é JSON
  }

  return { ok: false, status: res.status, erro };
}

function getHeaders(token: string | null): HeadersInit {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export async function listarEpicos(
  token: string | null,
  espacoId: string,
  params?: ParametrosListarEpicos
): Promise<ResultadoApi<EpicoDTO[]>> {
  const query = new URLSearchParams();
  const projId = params?.projetoId || params?.projeto_id;
  if (projId && projId !== 'todos') {
    query.set('projeto_id', projId);
  }
  if (params?.status) {
    query.set('status', params.status);
  }

  const qs = query.toString() ? `?${query.toString()}` : '';
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos${qs}`;

  try {
    const res = await fetch(url, {
      method: 'GET',
      headers: getHeaders(token)
    });
    return lidarResposta<EpicoDTO[]>(res);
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

export async function obterEpico(
  token: string | null,
  espacoId: string,
  epicoId: string
): Promise<ResultadoApi<EpicoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos/${epicoId}`;

  try {
    const res = await fetch(url, {
      method: 'GET',
      headers: getHeaders(token)
    });
    return lidarResposta<EpicoDTO>(res);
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

export async function criarEpico(
  token: string | null,
  espacoId: string,
  payload: CriarEpicoPayload
): Promise<ResultadoApi<EpicoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos`;

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: getHeaders(token),
      body: JSON.stringify(payload)
    });
    return lidarResposta<EpicoDTO>(res);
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

export async function editarEpico(
  token: string | null,
  espacoId: string,
  epicoId: string,
  payload: EditarEpicoPayload
): Promise<ResultadoApi<EpicoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos/${epicoId}`;

  try {
    const res = await fetch(url, {
      method: 'PUT',
      headers: getHeaders(token),
      body: JSON.stringify(payload)
    });
    return lidarResposta<EpicoDTO>(res);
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

export async function alterarStatusEpico(
  token: string | null,
  espacoId: string,
  epicoId: string,
  status: StatusEpico
): Promise<ResultadoApi<EpicoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos/${epicoId}/status`;

  try {
    const res = await fetch(url, {
      method: 'PATCH',
      headers: getHeaders(token),
      body: JSON.stringify({ status })
    });
    return lidarResposta<EpicoDTO>(res);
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

export async function excluirEpico(
  token: string | null,
  espacoId: string,
  epicoId: string
): Promise<ResultadoApi<null>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/epicos/${epicoId}`;

  try {
    const res = await fetch(url, {
      method: 'DELETE',
      headers: getHeaders(token)
    });
    return lidarResposta<null>(res);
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
