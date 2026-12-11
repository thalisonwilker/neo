import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { LancamentosView } from './lancamentos-view';
import { OrcamentoDashboardView } from './orcamento-dashboard-view';
import { SaldoView } from './saldo-view';
import type { ListaLancamentosDTO, ResumoOrcamentoDTO } from '../types';

const mocks = vi.hoisted(() => ({
  tipo: 'trabalho' as string | null,
  resumo: vi.fn(),
  listar: vi.fn(),
  criar: vi.fn(),
  excluir: vi.fn(),
  teto: vi.fn(),
  editar: vi.fn()
}));

vi.mock('next/link', () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  )
}));

const getToken = async () => 'tok';
vi.mock('@/features/auth/session', () => ({ useAuth: () => ({ getToken }) }));

vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () =>
    mocks.tipo === null
      ? null
      : { usuario: { espacos: [{ id: 'e1', nome: 'Meu Trabalho', tipo: mocks.tipo }] } }
}));

vi.mock('@/features/espacos/components/espaco-dashboard', () => ({
  EspacoNaoEncontrado: () => <h1>Espaço não encontrado</h1>
}));

vi.mock('../api', () => ({
  obterResumoOrcamento: mocks.resumo,
  listarLancamentos: mocks.listar,
  criarLancamento: mocks.criar,
  editarLancamento: mocks.editar,
  excluirLancamento: mocks.excluir,
  definirTetoProjeto: mocks.teto
}));

const zero = { receitas_centavos: 0, despesas_centavos: 0, saldo_centavos: 0 };

const RESUMO: ResumoOrcamentoDTO = {
  mes: '2026-12',
  no_mes: { receitas_centavos: 10_000, despesas_centavos: 29_000, saldo_centavos: -19_000 },
  acumulado: { receitas_centavos: 210_000, despesas_centavos: 79_000, saldo_centavos: 131_000 },
  por_projeto: [
    {
      projeto_id: 'p1',
      nome: 'Portal',
      status: 'em_andamento',
      mes: { receitas_centavos: 0, despesas_centavos: 25_000, saldo_centavos: -25_000 },
      acumulado: { receitas_centavos: 200_000, despesas_centavos: 75_000, saldo_centavos: 125_000 },
      planejado_centavos: 100_000,
      percentual_consumido: 75
    },
    {
      projeto_id: 'p2',
      nome: 'App',
      status: 'planejamento',
      mes: zero,
      acumulado: zero,
      planejado_centavos: null,
      percentual_consumido: null
    }
  ],
  evolucao: ['2026-07', '2026-08', '2026-09', '2026-10', '2026-11', '2026-12'].map((mes) => ({
    mes,
    ...zero
  }))
};

const LISTA: ListaLancamentosDTO = {
  itens: [
    {
      id: 'l1',
      espaco_id: 'e1',
      projeto_id: 'p1',
      nome_projeto: 'Portal',
      tipo: 'despesa',
      valor_centavos: 30_000,
      data: '2026-12-02',
      descricao: 'Hospedagem',
      criado_em: '2026-12-02T10:00:00Z',
      atualizado_em: '2026-12-02T10:00:00Z'
    }
  ],
  total: 1,
  pagina: 1,
  tamanho_pagina: 20,
  paginas: 1,
  total_receitas_centavos: 0,
  total_despesas_centavos: 30_000
};

const ok = <T,>(data: T) => ({ ok: true, status: 200, data });

beforeEach(() => {
  vi.clearAllMocks();
  mocks.tipo = 'trabalho';
  mocks.resumo.mockResolvedValue(ok(RESUMO));
  mocks.listar.mockResolvedValue(ok(LISTA));
});

describe('0050 AC-8: acesso por tipo de Espaço', () => {
  it('bloqueia Espaço que não é Trabalho e trata Espaço inexistente', () => {
    mocks.tipo = 'pessoal';
    const { rerender } = render(<OrcamentoDashboardView espacoId='e1' />);
    expect(
      screen.getByText('Orçamentos disponíveis apenas em Espaços de Trabalho')
    ).toBeInTheDocument();
    expect(mocks.resumo).not.toHaveBeenCalled();

    mocks.tipo = null;
    rerender(<SaldoView espacoId='e1' />);
    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();
  });
});

describe('0050 AC-8: Dashboard', () => {
  it('mostra totais do mês e acumulados em R$, com saldo negativo e evolução', async () => {
    render(<OrcamentoDashboardView espacoId='e1' />);
    const mes = await screen.findByRole('list', { name: 'Totais — mês' });
    const texto = (mes.textContent ?? '').replace(/\s/g, ' ');
    expect(texto).toContain('R$ 100,00');
    expect(texto).toContain('R$ 290,00');
    expect(texto).toContain('-R$ 190,00');
    const acumulado = screen.getByRole('list', { name: 'Totais — acumulado' });
    expect((acumulado.textContent ?? '').replace(/\s/g, ' ')).toContain('R$ 1.310,00');
    expect(
      screen.getByRole('figure', { name: 'Evolução dos últimos 6 meses' })
    ).toBeInTheDocument();
    expect(mocks.resumo).toHaveBeenCalledWith('tok', 'e1', expect.stringMatching(/^\d{4}-\d{2}$/));
  });

  it('exibe erro com nova tentativa', async () => {
    mocks.resumo.mockResolvedValueOnce({
      ok: false,
      status: 500,
      erro: { erro: 'x', mensagem: 'Falha ao carregar' }
    });
    render(<OrcamentoDashboardView espacoId='e1' />);
    expect(await screen.findByText('Falha ao carregar')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Tentar novamente' }));
    expect(await screen.findByRole('list', { name: 'Totais — mês' })).toBeInTheDocument();
  });
});

describe('0050 AC-8: Receitas e Despesas', () => {
  it('lista despesas filtrando por tipo e mostra o total do filtro', async () => {
    render(<LancamentosView espacoId='e1' tipo='despesa' />);
    expect(await screen.findByText('Hospedagem')).toBeInTheDocument();
    expect(screen.getByText('02/12/2026')).toBeInTheDocument();
    expect(screen.getAllByText('Portal').length).toBeGreaterThan(0);
    expect(screen.getByText(/1 lançamento · total/)).toHaveTextContent('R$ 300,00');
    expect(mocks.listar).toHaveBeenCalledWith(
      'tok',
      'e1',
      expect.objectContaining({ tipo: 'despesa', pagina: 1 })
    );
  });

  it('mostra estado vazio', async () => {
    mocks.listar.mockResolvedValue(ok({ ...LISTA, itens: [], total: 0 }));
    render(<LancamentosView espacoId='e1' tipo='receita' />);
    expect(await screen.findByText(/Nenhuma receita encontrada/)).toBeInTheDocument();
  });

  it('valida o valor antes de enviar e cria o lançamento com centavos inteiros', async () => {
    mocks.criar.mockResolvedValue(ok({}));
    render(<LancamentosView espacoId='e1' tipo='despesa' />);
    await screen.findByText('Hospedagem');
    fireEvent.click(screen.getByRole('button', { name: /Nova despesa/ }));
    const dialogo = await screen.findByRole('dialog');

    fireEvent.change(within(dialogo).getByLabelText(/Descrição/), { target: { value: 'Domínio' } });
    fireEvent.change(within(dialogo).getByLabelText(/Valor/), { target: { value: '0' } });
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Registrar despesa' }));
    expect(await within(dialogo).findByRole('alert')).toHaveTextContent('maior que zero');
    expect(mocks.criar).not.toHaveBeenCalled();

    fireEvent.change(within(dialogo).getByLabelText(/Valor/), { target: { value: '1.250,50' } });
    fireEvent.change(within(dialogo).getByLabelText(/Projeto/), { target: { value: 'p1' } });
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Registrar despesa' }));
    await waitFor(() => expect(mocks.criar).toHaveBeenCalledTimes(1));
    expect(mocks.criar.mock.calls[0][2]).toMatchObject({
      tipo: 'despesa',
      valor_centavos: 125050,
      descricao: 'Domínio',
      projeto_id: 'p1'
    });
  });

  it('confirma antes de excluir e recarrega a lista', async () => {
    mocks.excluir.mockResolvedValue(ok(null));
    render(<LancamentosView espacoId='e1' tipo='despesa' />);
    fireEvent.click(await screen.findByRole('button', { name: 'Excluir Hospedagem' }));
    expect(await screen.findByText('Excluir despesa?')).toBeInTheDocument();
    expect(mocks.excluir).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'Excluir' }));
    await waitFor(() => expect(mocks.excluir).toHaveBeenCalledWith('tok', 'e1', 'l1'));
    await waitFor(() => expect(mocks.listar.mock.calls.length).toBeGreaterThan(1));
  });
});

describe('0050 AC-8: Saldo e teto', () => {
  it('mostra saldo por projeto e percentual do teto consumido', async () => {
    render(<SaldoView espacoId='e1' />);
    expect(await screen.findByText('Portal')).toBeInTheDocument();
    expect(screen.getByText('75% do teto consumido')).toBeInTheDocument();
    expect(screen.getByRole('progressbar', { name: 'Teto consumido' })).toHaveAttribute(
      'aria-valuenow',
      '75'
    );
    expect(screen.getByText('Sem teto')).toBeInTheDocument();
  });

  it('define o teto em centavos e rejeita valor inválido', async () => {
    mocks.teto.mockResolvedValue(ok({ projeto_id: 'p2', valor_planejado_centavos: 5_000_000 }));
    render(<SaldoView espacoId='e1' />);
    fireEvent.click(await screen.findByRole('button', { name: 'Definir teto de App' }));
    const dialogo = await screen.findByRole('dialog');
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Salvar teto' }));
    expect(await within(dialogo).findByRole('alert')).toBeInTheDocument();
    expect(mocks.teto).not.toHaveBeenCalled();

    fireEvent.change(within(dialogo).getByLabelText(/Valor planejado/), {
      target: { value: '50.000,00' }
    });
    fireEvent.click(within(dialogo).getByRole('button', { name: 'Salvar teto' }));
    await waitFor(() => expect(mocks.teto).toHaveBeenCalledWith('tok', 'e1', 'p2', 5_000_000));
  });
});
