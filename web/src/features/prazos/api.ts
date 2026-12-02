import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';
import type { ParametrosPrazos, PrazosConsolidadosDTO } from './types';
import type { StatusTarefa, TarefaDTO } from '@/features/tarefas/types';

export type ResultadoApi<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; erro: ErroApiDTO };

async function lidarResposta<T>(res: Response): Promise<ResultadoApi<T>> {
  if (res.ok) {
    const data = (await res.json()) as T;
    return { ok: true, status: res.status, data };
  }

  let erro: ErroApiDTO = {
    erro: 'erro_inesperado',
    mensagem: 'Ocorreu um erro ao processar a requisição de prazos.'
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

export async function obterPrazosConsolidados(
  token: string | null,
  espacoId: string,
  params?: ParametrosPrazos
): Promise<ResultadoApi<PrazosConsolidadosDTO>> {
  const query = new URLSearchParams();
  if (params?.projeto_id && params.projeto_id !== 'todos') {
    query.set('projeto_id', params.projeto_id);
  }
  if (params?.periodo && params.periodo !== 'todos') {
    query.set('periodo', params.periodo);
  }

  const qs = query.toString() ? `?${query.toString()}` : '';
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/prazos${qs}`;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  try {
    const res = await fetch(url, { method: 'GET', headers });
    return lidarResposta<PrazosConsolidadosDTO>(res);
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

export async function alterarStatusTarefa(
  token: string | null,
  espacoId: string,
  tarefaId: string,
  novoStatus: StatusTarefa
): Promise<ResultadoApi<TarefaDTO>> {
  const url = `${getNeoApiBaseUrl()}/v1/espacos/${espacoId}/tarefas/${tarefaId}/status`;

  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  try {
    const res = await fetch(url, {
      method: 'PATCH',
      headers,
      body: JSON.stringify({ status: novoStatus })
    });
    return lidarResposta<TarefaDTO>(res);
  } catch (err) {
    return {
      ok: false,
      status: 0,
      erro: {
        erro: 'erro_rede',
        mensagem: (err as Error).message || 'Falha ao atualizar status da tarefa.'
      }
    };
  }
}
