import { describe, expect, it, vi } from 'vitest';

import {
  atualizarConfiguracaoProjetosEspaco,
  criarEspaco,
  criarProjeto,
  fetchConfiguracaoProjeto,
  fetchConfiguracaoProjetosEspaco,
  fetchProjeto,
  fetchProjetos
} from './neo-client';

const payload = {
  nome: 'Faculdade',
  tipo: 'estudos' as const,
  meta_semanal: 12,
  agentes_sugeridos: true
};

const resposta = (status: number, corpo: unknown) =>
  new Response(JSON.stringify(corpo), {
    status,
    headers: { 'Content-Type': 'application/json' }
  });

describe('0040 AC-10 e AC-11: cliente criarEspaco', () => {
  it('envia POST /v1/espacos com o token e devolve o Espaço criado', async () => {
    const espaco = { id: 'e2', ...payload, criado_em: '2026-11-22T13:00:00Z' };
    const fetchImpl = vi.fn().mockResolvedValue(resposta(201, espaco));

    const resultado = await criarEspaco('tok', payload, fetchImpl);

    expect(resultado).toEqual({ ok: true, status: 201, espaco });
    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe('http://localhost:8000/v1/espacos');
    expect(init.method).toBe('POST');
    expect(init.headers.Authorization).toBe('Bearer tok');
    expect(JSON.parse(init.body)).toEqual(payload);
  });

  it('422 devolve o campo e a mensagem da API', async () => {
    const erro = { erro: 'dados_invalidos', mensagem: 'Nome inválido.', campo: 'nome' };
    const fetchImpl = vi.fn().mockResolvedValue(resposta(422, erro));
    expect(await criarEspaco('tok', payload, fetchImpl)).toEqual({
      ok: false,
      status: 422,
      erro
    });
  });

  it('falha de rede vira 503 api_indisponivel', async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new TypeError('Failed to fetch'));
    const resultado = await criarEspaco('tok', payload, fetchImpl);
    expect(resultado).toMatchObject({ ok: false, status: 503, erro: { erro: 'api_indisponivel' } });
  });

  it('sem token não chama a API', async () => {
    const fetchImpl = vi.fn();
    const resultado = await criarEspaco(null, payload, fetchImpl);
    expect(resultado).toMatchObject({ ok: false, status: 401 });
    expect(fetchImpl).not.toHaveBeenCalled();
  });
});

describe('0044 AC-5 e AC-7: cliente Projetos (criarProjeto, fetchProjeto, fetchConfiguracaoProjeto)', () => {
  const projetoMock = {
    id: 'p1',
    espaco_id: 'e1',
    criado_por_usuario_id: 'u1',
    nome: 'Neo ERP',
    descricao: null,
    objetivo: null,
    tipo: 'desenvolvimento_software' as const,
    ciclo_vida: 'evolucao_continua' as const,
    status: 'planejamento' as const,
    prioridade: 'normal' as const,
    metodologia: 'kanban' as const,
    data_inicio: null,
    prazo_final: null,
    data_encerramento: null,
    estimativa_horas: null,
    meta_semanal_horas: null,
    criado_em: '2026-11-28T17:00:00Z',
    atualizado_em: '2026-11-28T17:00:00Z',
    configuracao: {
      projeto_id: 'p1',
      tarefas: true,
      epicos: true,
      roadmap: true,
      controle_horas: true,
      documentacao: true,
      controle_financeiro: false,
      git_deploys: false,
      agentes_skills: false,
      workflows_automacoes: false,
      criado_em: '2026-11-28T17:00:00Z',
      atualizado_em: '2026-11-28T17:00:00Z'
    }
  };

  it('criarProjeto envia Idempotency-Key e trata 201, 200 e 409', async () => {
    const fetchImpl = vi
      .fn()
      .mockResolvedValueOnce(resposta(201, projetoMock))
      .mockResolvedValueOnce(resposta(200, projetoMock))
      .mockResolvedValueOnce(
        resposta(409, { erro: 'idempotencia_conflitante', mensagem: 'Chave em conflito.' })
      );

    const r1 = await criarProjeto('tok', 'e1', { nome: 'Neo ERP' }, 'chave-1', fetchImpl);
    expect(r1).toEqual({ ok: true, status: 201, projeto: projetoMock });
    expect(fetchImpl.mock.calls[0][0]).toBe('http://localhost:8000/v1/espacos/e1/projetos');
    expect(fetchImpl.mock.calls[0][1].headers['Idempotency-Key']).toBe('chave-1');

    const r2 = await criarProjeto('tok', 'e1', { nome: 'Neo ERP' }, 'chave-1', fetchImpl);
    expect(r2).toEqual({ ok: true, status: 200, projeto: projetoMock });

    const r3 = await criarProjeto('tok', 'e1', { nome: 'Outro' }, 'chave-1', fetchImpl);
    expect(r3).toMatchObject({
      ok: false,
      status: 409,
      erro: { erro: 'idempotencia_conflitante' }
    });
  });

  it('criarProjeto trata 404, 422, rede 503 e ausencia de token 401', async () => {
    expect(await criarProjeto(null, 'e1', { nome: 'X' }, 'k', vi.fn())).toMatchObject({
      ok: false,
      status: 401
    });

    const fetch404 = vi
      .fn()
      .mockResolvedValueOnce(resposta(404, { erro: 'espaco_nao_encontrado', mensagem: 'N/A' }))
      .mockResolvedValueOnce(
        resposta(422, { erro: 'dados_invalidos', mensagem: 'Inválido', campo: 'nome' })
      )
      .mockRejectedValueOnce(new TypeError('offline'));

    expect(await criarProjeto('tok', 'e1', { nome: 'X' }, undefined, fetch404)).toMatchObject({
      ok: false,
      status: 404
    });
    expect(await criarProjeto('tok', 'e1', { nome: 'X' }, undefined, fetch404)).toMatchObject({
      ok: false,
      status: 422
    });
    expect(await criarProjeto('tok', 'e1', { nome: 'X' }, undefined, fetch404)).toMatchObject({
      ok: false,
      status: 503
    });
  });

  it('fetchProjeto e fetchConfiguracaoProjeto tratam 200, 404, 503 e sem token', async () => {
    expect(await fetchProjeto(null, 'e1', 'p1', vi.fn())).toMatchObject({ ok: false, status: 401 });
    expect(await fetchConfiguracaoProjeto(null, 'e1', 'p1', vi.fn())).toMatchObject({
      ok: false,
      status: 401
    });

    const fetchImpl = vi
      .fn()
      .mockResolvedValueOnce(resposta(200, projetoMock))
      .mockResolvedValueOnce(resposta(200, projetoMock.configuracao))
      .mockResolvedValueOnce(resposta(404, { erro: 'projeto_nao_encontrado', mensagem: 'N/A' }))
      .mockRejectedValueOnce(new TypeError('offline'));

    expect(await fetchProjeto('tok', 'e1', 'p1', fetchImpl)).toEqual({
      ok: true,
      status: 200,
      projeto: projetoMock
    });
    expect(await fetchConfiguracaoProjeto('tok', 'e1', 'p1', fetchImpl)).toEqual({
      ok: true,
      status: 200,
      configuracao: projetoMock.configuracao
    });
    expect(await fetchProjeto('tok', 'e1', 'p2', fetchImpl)).toMatchObject({
      ok: false,
      status: 404,
      erro: { erro: 'projeto_nao_encontrado' }
    });
    expect(await fetchConfiguracaoProjeto('tok', 'e1', 'p2', fetchImpl)).toMatchObject({
      ok: false,
      status: 503
    });
  });

  it('fetchProjetos trata 200 com query params, 401 sem token e erros 404, 422 e 503', async () => {
    expect(await fetchProjetos(null, 'e1', undefined, vi.fn())).toMatchObject({
      ok: false,
      status: 401
    });

    const listaMock = {
      itens: [projetoMock],
      total_geral: 5,
      total_filtrado: 1,
      total_ativos: 3,
      pagina: 1,
      tamanho_pagina: 20,
      total_paginas: 1
    };

    const fetchImpl = vi
      .fn()
      .mockResolvedValueOnce(resposta(200, listaMock))
      .mockResolvedValueOnce(
        resposta(422, { erro: 'tipo_espaco_nao_suportado', mensagem: 'Inválido' })
      )
      .mockRejectedValueOnce(new TypeError('offline'));

    const resSucesso = await fetchProjetos(
      'tok',
      'e1',
      {
        busca: 'portal',
        status: 'em_andamento',
        tipo: 'desenvolvimento_software',
        ordenar_por: 'nome',
        ordem: 'asc',
        pagina: 2,
        tamanho_pagina: 10
      },
      fetchImpl
    );

    expect(fetchImpl).toHaveBeenNthCalledWith(
      1,
      'http://localhost:8000/v1/espacos/e1/projetos?busca=portal&status=em_andamento&tipo=desenvolvimento_software&ordenar_por=nome&ordem=asc&pagina=2&tamanho_pagina=10',
      expect.objectContaining({
        method: 'GET',
        headers: { Authorization: 'Bearer tok' }
      })
    );
    expect(resSucesso).toEqual({
      ok: true,
      status: 200,
      lista: listaMock
    });

    const res422 = await fetchProjetos('tok', 'e1', undefined, fetchImpl);
    expect(res422).toMatchObject({
      ok: false,
      status: 422,
      erro: { erro: 'tipo_espaco_nao_suportado' }
    });

    const resOffline = await fetchProjetos('tok', 'e1', undefined, fetchImpl);
    expect(resOffline).toMatchObject({
      ok: false,
      status: 503
    });
  });
});

describe('0046 AC-1, AC-4, AC-9: cliente fetchConfiguracaoProjetosEspaco', () => {
  it('sem token devolve 401', async () => {
    const res = await fetchConfiguracaoProjetosEspaco(null, 'e1');
    expect(res).toMatchObject({ ok: false, status: 401 });
  });

  it('sucesso 200 devolve configuracao e balanço', async () => {
    const mock = {
      espaco_id: 'e1',
      padroes: {
        tipo: 'desenvolvimento_software',
        ciclo_vida: 'evolucao_continua',
        metodologia: 'kanban',
        prioridade: 'normal'
      },
      recursos_padrao: { tarefas: true },
      politica_carga_horaria: 'alerta',
      alertas: { ativo: true, dias_antecedencia: 7 },
      visibilidade: { status_padrao: ['planejamento'] },
      arquivamento: { ativo: false },
      balanco_carga_horaria: {
        meta_semanal_espaco: 30,
        horas_alocadas_projetos: 15,
        horas_disponiveis: 15,
        percentual_comprometimento: 50,
        em_sobrecarga: false,
        projetos_continuos_sem_meta: 0,
        politica: 'alerta'
      },
      criado_em: '2026-01-01T00:00:00Z',
      atualizado_em: '2026-01-01T00:00:00Z'
    };
    const fetchImpl = vi.fn().mockResolvedValue(resposta(200, mock));

    const res = await fetchConfiguracaoProjetosEspaco('tok', 'e1', fetchImpl);
    expect(res).toEqual({ ok: true, status: 200, configuracao: mock });
    expect(fetchImpl).toHaveBeenCalledWith(
      'http://localhost:8000/v1/espacos/e1/projetos/configuracoes',
      expect.objectContaining({ method: 'GET', headers: { Authorization: 'Bearer tok' } })
    );
  });

  it('erro 404 neutro mapeia corretamente', async () => {
    const fetchImpl = vi
      .fn()
      .mockResolvedValue(
        resposta(404, { erro: 'espaco_nao_encontrado', mensagem: 'Espaço não encontrado.' })
      );
    const res = await fetchConfiguracaoProjetosEspaco('tok', 'e1', fetchImpl);
    expect(res).toMatchObject({ ok: false, status: 404, erro: { erro: 'espaco_nao_encontrado' } });
  });

  it('falha de rede mapeia 503', async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new Error('Network error'));
    const res = await fetchConfiguracaoProjetosEspaco('tok', 'e1', fetchImpl);
    expect(res).toMatchObject({ ok: false, status: 503 });
  });
});

describe('0046 AC-2, AC-3, AC-6, AC-7, AC-8: cliente atualizarConfiguracaoProjetosEspaco', () => {
  const payloadAtualizar = {
    padroes: {
      tipo: 'marketing' as const,
      ciclo_vida: 'prazo_definido' as const,
      metodologia: 'scrum' as const,
      prioridade: 'alta' as const
    },
    recursos_padrao: {
      tarefas: true,
      epicos: false,
      roadmap: false,
      controle_horas: true,
      documentacao: true,
      controle_financeiro: true,
      git_deploys: false,
      agentes_skills: false,
      workflows_automacoes: false
    },
    politica_carga_horaria: 'restritiva' as const,
    alertas: {
      ativo: true,
      dias_antecedencia: 15,
      alerta_prazo_proximo: true,
      alerta_prazo_vencido: false
    },
    visibilidade: {
      status_padrao: ['em_andamento' as const]
    },
    arquivamento: {
      ativo: true,
      dias_apos_conclusao: 45,
      dias_apos_cancelamento: 60,
      dias_inatividade: 120
    }
  };

  it('sem token devolve 401', async () => {
    const res = await atualizarConfiguracaoProjetosEspaco(null, 'e1', payloadAtualizar);
    expect(res).toMatchObject({ ok: false, status: 401 });
  });

  it('envia PUT com JSON no body e retorna configuracao atualizada', async () => {
    const respostaMock = {
      espaco_id: 'e1',
      ...payloadAtualizar,
      balanco_carga_horaria: {
        meta_semanal_espaco: 30,
        horas_alocadas_projetos: 0,
        horas_disponiveis: 30,
        percentual_comprometimento: 0,
        em_sobrecarga: false,
        projetos_continuos_sem_meta: 0,
        politica: 'restritiva'
      },
      criado_em: '2026-01-01T00:00:00Z',
      atualizado_em: '2026-01-01T01:00:00Z'
    };
    const fetchImpl = vi.fn().mockResolvedValue(resposta(200, respostaMock));

    const res = await atualizarConfiguracaoProjetosEspaco('tok', 'e1', payloadAtualizar, fetchImpl);
    expect(res).toEqual({ ok: true, status: 200, configuracao: respostaMock });

    const [url, init] = fetchImpl.mock.calls[0];
    expect(url).toBe('http://localhost:8000/v1/espacos/e1/projetos/configuracoes');
    expect(init.method).toBe('PUT');
    expect(init.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(init.body)).toEqual(payloadAtualizar);
  });

  it('422 dados invalidos retorna erro de validacao', async () => {
    const fetchImpl = vi.fn().mockResolvedValue(
      resposta(422, {
        erro: 'dados_invalidos',
        mensagem: 'Status inválido.',
        campo: 'visibilidade_status'
      })
    );
    const res = await atualizarConfiguracaoProjetosEspaco('tok', 'e1', payloadAtualizar, fetchImpl);
    expect(res).toMatchObject({ ok: false, status: 422, erro: { erro: 'dados_invalidos' } });
  });

  it('falha de rede mapeia 503', async () => {
    const fetchImpl = vi.fn().mockRejectedValue(new Error('Network error'));
    const res = await atualizarConfiguracaoProjetosEspaco('tok', 'e1', payloadAtualizar, fetchImpl);
    expect(res).toMatchObject({ ok: false, status: 503 });
  });
});
