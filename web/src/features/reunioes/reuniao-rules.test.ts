import { describe, expect, it } from 'vitest';
import { separarReunioes } from './reuniao-rules';
import type { ReuniaoDTO } from './types';

const reuniao = (id: string, data_inicio: string, status: ReuniaoDTO['status'] = 'agendada') =>
  ({
    id,
    espaco_id: 'e1',
    projeto_id: null,
    titulo: id,
    data_inicio,
    data_fim: new Date(new Date(data_inicio).getTime() + 60 * 60 * 1000).toISOString(),
    link_url: null,
    pauta: null,
    status,
    nome_projeto: null
  }) as ReuniaoDTO;

describe('separarReunioes', () => {
  it('AC-8: separa próximas agendadas do histórico e ordena cada grupo', () => {
    const agora = new Date('2026-11-29T12:00:00Z');
    const resultado = separarReunioes(
      [
        reuniao('mais-tarde', '2026-11-29T15:00:00Z'),
        reuniao('passada', '2026-11-28T10:00:00Z'),
        reuniao('realizada', '2026-11-29T16:00:00Z', 'realizada'),
        reuniao('mais-cedo', '2026-11-29T13:00:00Z')
      ],
      agora
    );

    expect(resultado.futuras.map((item) => item.id)).toEqual(['mais-cedo', 'mais-tarde']);
    expect(resultado.historico.map((item) => item.id)).toEqual(['realizada', 'passada']);
  });
});
