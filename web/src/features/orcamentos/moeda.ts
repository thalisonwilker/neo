const FORMATO_BRL = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

/** Formata centavos inteiros como moeda BRL (ex.: 123456 -> "R$ 1.234,56"). */
export function formatarBRL(centavos: number): string {
  return FORMATO_BRL.format(centavos / 100);
}

/**
 * Converte texto digitado em centavos inteiros, sem usar ponto flutuante.
 * Aceita "1234,56", "1.234,56", "1234.56", "R$ 10" e "10,5". Retorna null se inválido ou <= 0.
 */
export function converterParaCentavos(texto: string): number | null {
  let limpo = texto.replace(/R\$|\s/g, '');
  if (!limpo) return null;
  if (limpo.includes(',')) {
    limpo = limpo.replace(/\./g, '').replace(',', '.');
  }
  const m = /^(\d{1,11})(?:\.(\d{1,2}))?$/.exec(limpo);
  if (!m) return null;
  const centavos = Number(m[1]) * 100 + Number((m[2] ?? '').padEnd(2, '0') || '0');
  return centavos > 0 && centavos <= 99_999_999_999 ? centavos : null;
}

/** Centavos como texto editável ("1234,56"). */
export function centavosParaEntrada(centavos: number): string {
  const inteiro = Math.trunc(centavos / 100);
  const resto = String(centavos % 100).padStart(2, '0');
  return `${inteiro},${resto}`;
}

/** Mês corrente no formato AAAA-MM (fuso local do navegador). */
export function mesAtual(): string {
  const agora = new Date();
  return `${agora.getFullYear()}-${String(agora.getMonth() + 1).padStart(2, '0')}`;
}

const MESES = [
  'janeiro',
  'fevereiro',
  'março',
  'abril',
  'maio',
  'junho',
  'julho',
  'agosto',
  'setembro',
  'outubro',
  'novembro',
  'dezembro'
];

/** "2026-12" -> "dezembro de 2026". */
export function rotuloDoMes(mes: string): string {
  const [ano, m] = mes.split('-');
  return `${MESES[Number(m) - 1] ?? mes} de ${ano}`;
}

/** "2026-12" -> "dez/26". */
export function rotuloCurtoDoMes(mes: string): string {
  const [ano, m] = mes.split('-');
  return `${(MESES[Number(m) - 1] ?? mes).slice(0, 3)}/${ano.slice(2)}`;
}

/** "2026-12-05" -> "05/12/2026" sem passar por Date (evita deslocamento de fuso). */
export function formatarData(iso: string): string {
  const [ano, mes, dia] = iso.split('-');
  return `${dia}/${mes}/${ano}`;
}
