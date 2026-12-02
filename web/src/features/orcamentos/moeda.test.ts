import { describe, expect, it } from 'vitest';
import {
  centavosParaEntrada,
  converterParaCentavos,
  formatarBRL,
  formatarData,
  rotuloCurtoDoMes,
  rotuloDoMes
} from './moeda';

describe('0050: moeda e datas', () => {
  it('converte texto em centavos sem ponto flutuante', () => {
    expect(converterParaCentavos('1.234,56')).toBe(123456);
    expect(converterParaCentavos('1234,56')).toBe(123456);
    expect(converterParaCentavos('1234.56')).toBe(123456);
    expect(converterParaCentavos('R$ 10')).toBe(1000);
    expect(converterParaCentavos('10,5')).toBe(1050);
    expect(converterParaCentavos('0,29')).toBe(29);
    expect(converterParaCentavos('19,90')).toBe(1990);
    expect(converterParaCentavos('999999999,99')).toBe(99_999_999_999);
  });

  it('rejeita valores inválidos, zero, negativos e acima do limite', () => {
    for (const ruim of ['', 'abc', '0', '0,00', '-5', '1,234', '1,2,3', '1000000000,00']) {
      expect(converterParaCentavos(ruim), ruim).toBeNull();
    }
  });

  it('formata centavos em BRL e em texto editável', () => {
    expect(formatarBRL(123456).replace(/\s/g, ' ')).toBe('R$ 1.234,56');
    expect(formatarBRL(-5000).replace(/\s/g, ' ')).toContain('50,00');
    expect(centavosParaEntrada(123456)).toBe('1234,56');
    expect(centavosParaEntrada(5)).toBe('0,05');
    expect(converterParaCentavos(centavosParaEntrada(1990))).toBe(1990);
  });

  it('formata datas e meses sem deslocamento de fuso', () => {
    expect(formatarData('2026-12-05')).toBe('05/12/2026');
    expect(rotuloDoMes('2026-12')).toBe('dezembro de 2026');
    expect(rotuloCurtoDoMes('2026-03')).toBe('mar/26');
  });
});
