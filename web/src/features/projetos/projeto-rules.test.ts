import { describe, expect, it } from 'vitest';

import {
  aplicarMudancaDeTipo,
  assinaturaPayloadProjeto,
  cicloVidaSugeridoParaTipo,
  CONFIGURACAO_INICIAL_PROJETO,
  criarEstadoInicialWizard,
  formatarDataProjeto,
  formatarHorasProjeto,
  MAX_DESCRICAO_PROJETO,
  MAX_NOME_PROJETO,
  MAX_OBJETIVO_PROJETO,
  montarPayloadCriarProjeto,
  validarEtapaWizard,
  wizardFoiAlterado
} from './projeto-rules';

describe('0044 AC-2, AC-3, AC-4: regras puras do cadastro de Projeto', () => {
  it('inicia com os padrões definidos (Software, Evolução contínua, Normal, Kanban e 5+4 recursos)', () => {
    const estado = criarEstadoInicialWizard();
    expect(estado.tipo).toBe('desenvolvimento_software');
    expect(estado.ciclo_vida).toBe('evolucao_continua');
    expect(estado.prioridade).toBe('normal');
    expect(estado.metodologia).toBe('kanban');
    expect(estado.configuracao).toEqual(CONFIGURACAO_INICIAL_PROJETO);
    expect(wizardFoiAlterado(estado)).toBe(false);
  });

  it('AC-3: sugere Evolução contínua para Software e Prazo definido para outros tipos até edição manual', () => {
    expect(cicloVidaSugeridoParaTipo('desenvolvimento_software')).toBe('evolucao_continua');
    expect(cicloVidaSugeridoParaTipo('marketing')).toBe('prazo_definido');

    const inicial = criarEstadoInicialWizard();
    const comercial = aplicarMudancaDeTipo(inicial, 'comercial');
    expect(comercial.ciclo_vida).toBe('prazo_definido');

    const voltouSoftware = aplicarMudancaDeTipo(comercial, 'desenvolvimento_software');
    expect(voltouSoftware.ciclo_vida).toBe('evolucao_continua');

    const editadoManual = {
      ...voltouSoftware,
      ciclo_vida: 'prazo_definido' as const,
      cicloVidaEditadoManualmente: true
    };
    expect(aplicarMudancaDeTipo(editadoManual, 'desenvolvimento_software').ciclo_vida).toBe(
      'prazo_definido'
    );
  });

  it('AC-2 e AC-3: valida limites, datas e horas na etapa correspondente', () => {
    const base = criarEstadoInicialWizard();
    expect(validarEtapaWizard(1, base).nome).toBe('Informe o nome do projeto.');
    expect(
      validarEtapaWizard(1, { ...base, nome: 'x'.repeat(MAX_NOME_PROJETO + 1) }).nome
    ).toBeDefined();
    expect(
      validarEtapaWizard(1, {
        ...base,
        nome: 'Neo',
        descricao: 'd'.repeat(MAX_DESCRICAO_PROJETO + 1),
        objetivo: 'o'.repeat(MAX_OBJETIVO_PROJETO + 1)
      })
    ).toMatchObject({
      descricao: expect.any(String),
      objetivo: expect.any(String)
    });

    const prazoInvalido = {
      ...base,
      nome: 'Neo',
      ciclo_vida: 'prazo_definido' as const,
      data_inicio: '2026-12-15',
      prazo_final: '2026-12-01',
      estimativa_horas: '-2'
    };
    expect(validarEtapaWizard(2, prazoInvalido)).toEqual({
      prazo_final: 'O prazo final não pode ser anterior à data de início.',
      estimativa_horas: 'Informe um número válido igual ou maior que 0.'
    });

    const metaInvalida = {
      ...base,
      nome: 'Neo',
      ciclo_vida: 'evolucao_continua' as const,
      meta_semanal_horas: '169'
    };
    expect(validarEtapaWizard(2, metaInvalida).meta_semanal_horas).toBe(
      'A meta semanal deve estar entre 0 e 168 horas.'
    );
  });

  it('AC-3 e AC-5: monta payload limpo sem campos incompatíveis e gera assinatura determinística', () => {
    const estado = {
      ...criarEstadoInicialWizard(),
      nome: '  SaaS Neo  ',
      ciclo_vida: 'evolucao_continua' as const,
      prazo_final: '2026-12-31',
      meta_semanal_horas: '20,5',
      estimativa_horas: '120'
    };
    const payload = montarPayloadCriarProjeto(estado);
    expect(payload.nome).toBe('SaaS Neo');
    expect(payload.prazo_final).toBeNull();
    expect(payload.meta_semanal_horas).toBe(20.5);
    expect(payload.estimativa_horas).toBe(120);

    const payload2 = montarPayloadCriarProjeto({ ...estado, nome: 'Outro' });
    expect(assinaturaPayloadProjeto(payload)).not.toBe(assinaturaPayloadProjeto(payload2));
    expect(wizardFoiAlterado(estado)).toBe(true);
  });

  it('formata datas e horas em pt-BR', () => {
    expect(formatarDataProjeto(null)).toBe('Não informada');
    expect(formatarDataProjeto('2026-12-05')).toBe('05/12/2026');
    expect(formatarHorasProjeto(null)).toBe('Não informada');
    expect(formatarHorasProjeto(12.5)).toBe('12,5h');
    expect(formatarHorasProjeto(40)).toBe('40h');
  });
});
