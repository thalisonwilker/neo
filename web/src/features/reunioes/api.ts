import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';
import type {
  CriarReuniaoPayload,
  EditarReuniaoPayload,
  ParametrosListarReunioes,
  ReuniaoDTO,
  StatusReuniao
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
    mensagem: 'Ocorreu um erro ao processar a requisição de reuniões.'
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

export async function listarReunioes(
  token: string | null,
  espacoId: string,
  params?: ParametrosListarReunioes
): Promise<ResultadoApi<ReuniaoDTO[]>> {
  const query = new URLSearchParams();
  const projId = params?.projetoId || params?.projeto_id;
  if (projId && projId !== 'todos') {
    query.set('projeto_id', projId);
  }
  if (params?.status && params.status !== ('todos' as StatusReuniao)) {
    query.set('status', params.status);
  }

  const qs = query.toString() ? `?${query.toString()}` : '';
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes${qs}`;

  try {
    const res = await fetch(url, {
      method: 'GET',
      headers: getHeaders(token)
    });
    return lidarResposta<ReuniaoDTO[]>(res);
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

export async function obterReuniao(
  token: string | null,
  espacoId: string,
  reuniaoId: string
): Promise<ResultadoApi<ReuniaoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes/${reuniaoId}`;

  try {
    const res = await fetch(url, {
      method: 'GET',
      headers: getHeaders(token)
    });
    return lidarResposta<ReuniaoDTO>(res);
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

export async function criarReuniao(
  token: string | null,
  espacoId: string,
  payload: CriarReuniaoPayload
): Promise<ResultadoApi<ReuniaoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes`;

  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: getHeaders(token),
      body: JSON.stringify(payload)
    });
    return lidarResposta<ReuniaoDTO>(res);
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

export async function editarReuniao(
  token: string | null,
  espacoId: string,
  reuniaoId: string,
  payload: EditarReuniaoPayload
): Promise<ResultadoApi<ReuniaoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes/${reuniaoId}`;

  try {
    const res = await fetch(url, {
      method: 'PUT',
      headers: getHeaders(token),
      body: JSON.stringify(payload)
    });
    return lidarResposta<ReuniaoDTO>(res);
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

export async function alterarStatusReuniao(
  token: string | null,
  espacoId: string,
  reuniaoId: string,
  status: StatusReuniao
): Promise<ResultadoApi<ReuniaoDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes/${reuniaoId}/status`;

  try {
    const res = await fetch(url, {
      method: 'PATCH',
      headers: getHeaders(token),
      body: JSON.stringify({ status })
    });
    return lidarResposta<ReuniaoDTO>(res);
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

export async function excluirReuniao(
  token: string | null,
  espacoId: string,
  reuniaoId: string
): Promise<ResultadoApi<null>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/reunioes/${reuniaoId}`;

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
