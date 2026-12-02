import type { ReuniaoDTO } from './types';

const ordenarPorInicio = (a: ReuniaoDTO, b: ReuniaoDTO) =>
  new Date(a.data_inicio).getTime() - new Date(b.data_inicio).getTime();

export function separarReunioes(reunioes: ReuniaoDTO[], agora = new Date()) {
  const futuras: ReuniaoDTO[] = [];
  const historico: ReuniaoDTO[] = [];

  for (const reuniao of reunioes) {
    const emAndamento =
      new Date(reuniao.data_inicio) <= agora && new Date(reuniao.data_fim) >= agora;
    if (reuniao.status === 'agendada' && (new Date(reuniao.data_inicio) > agora || emAndamento)) {
      futuras.push(reuniao);
    } else {
      historico.push(reuniao);
    }
  }

  futuras.sort(ordenarPorInicio);
  historico.sort((a, b) => ordenarPorInicio(b, a));
  return { futuras, historico };
}
