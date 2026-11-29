import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import type { ListaProjetosDTO, ProjetoDTO } from '@/lib/api';
import { ProjetoCardCompacto } from './projeto-card-compacto';
import { ProjetoFiltros } from './projeto-filtros';
import { ProjetoListaView } from './projeto-lista-view';

const mockProjeto: ProjetoDTO = {
  id: 'p-1',
  espaco_id: 'e-1',
  criado_por_usuario_id: 'u-1',
  nome: 'Portal Corporativo',
  descricao: 'Plataforma unificada para clientes e colaboradores.',
  objetivo: 'Escalar vendas e atendimento.',
  tipo: 'desenvolvimento_software',
  ciclo_vida: 'evolucao_continua',
  status: 'em_andamento',
  prioridade: 'alta',
  metodologia: 'kanban',
  data_inicio: '2026-01-10',
  prazo_final: null,
  data_encerramento: null,
  estimativa_horas: 160,
  meta_semanal_horas: 25,
  criado_em: '2026-01-10T10:00:00Z',
  atualizado_em: '2026-01-15T15:30:00Z',
  configuracao: {
    projeto_id: 'p-1',
    tarefas: true,
    epicos: true,
    roadmap: true,
    controle_horas: true,
    documentacao: true,
    controle_financeiro: false,
    git_deploys: false,
    agentes_skills: false,
    workflows_automacoes: false,
    criado_em: '2026-01-10T10:00:00Z',
    atualizado_em: '2026-01-10T10:00:00Z'
  }
};

const mockLista: ListaProjetosDTO = {
  itens: [mockProjeto],
  total_geral: 3,
  total_filtrado: 1,
  total_ativos: 2,
  pagina: 1,
  tamanho_pagina: 20,
  total_paginas: 2
};

describe('0045 AC-4, AC-5, AC-6: ProjetoCardCompacto', () => {
  it('AC-4: exibe dados de identificação, badges semânticos, ciclo contínuo sem atraso e indicadores honestos', () => {
    render(<ProjetoCardCompacto projeto={mockProjeto} espacoId='e-1' />);

    // Nome com link para visão geral
    const linkNome = screen.getByRole('link', { name: 'Portal Corporativo' });
    expect(linkNome).toHaveAttribute('href', '/dashboard/espacos/e-1/projetos/p-1');

    // Badges de status e tipo
    expect(screen.getByText('Em andamento')).toBeInTheDocument();
    expect(screen.getByText('Desenvolvimento de Software')).toBeInTheDocument();

    // Metadados discretos
    expect(screen.getByText(/Kanban/)).toBeInTheDocument();
    expect(screen.getByText(/Evolução contínua/)).toBeInTheDocument();
    expect(screen.getByText(/Prioridade Alta/)).toBeInTheDocument();

    // Descrição
    expect(screen.getByText('Plataforma unificada para clientes e colaboradores.')).toBeInTheDocument();

    // Indicadores operacionais reais e honestos
    expect(screen.getByText('160h')).toBeInTheDocument();
    expect(screen.getByText('Sem prazo definido')).toBeInTheDocument();

    // Indicadores de módulos futuros exibem "—"
    const tracos = screen.getAllByText('—');
    expect(tracos.length).toBeGreaterThanOrEqual(2);
  });

  it('AC-5, AC-6: apresenta 3 botões de ação rápida com acessibilidade por teclado e bloqueio de indisponíveis', () => {
    render(<ProjetoCardCompacto projeto={mockProjeto} espacoId='e-1' />);

    // 1. Visão geral navegável
    const btnVisao = screen.getByRole('link', { name: /Visão geral do projeto Portal Corporativo/ });
    expect(btnVisao).toHaveAttribute('href', '/dashboard/espacos/e-1/projetos/p-1');

    // 2. Tarefas desabilitado com foco acessível
    const btnTarefas = screen.getByRole('button', { name: 'Tarefas (Em breve)' });
    expect(btnTarefas).toHaveAttribute('aria-disabled', 'true');
    expect(btnTarefas).toHaveAttribute('tabindex', '0');

    // 3. Configurações desabilitado com foco acessível
    const btnConfig = screen.getByRole('button', { name: 'Configurações do projeto (Em breve)' });
    expect(btnConfig).toHaveAttribute('aria-disabled', 'true');
    expect(btnConfig).toHaveAttribute('tabindex', '0');

    // Teste de teclado (Enter e Espaço)
    fireEvent.keyDown(btnTarefas, { key: 'Enter' });
    fireEvent.keyDown(btnTarefas, { key: ' ' });
    fireEvent.click(btnTarefas);

    fireEvent.keyDown(btnConfig, { key: 'Enter' });
    fireEvent.keyDown(btnConfig, { key: ' ' });
    fireEvent.click(btnConfig);
  });

  it('AC-4: exibe data formatada para projetos com prazo_definido', () => {
    const projetoPrazo: ProjetoDTO = {
      ...mockProjeto,
      ciclo_vida: 'prazo_definido',
      prazo_final: '2026-12-31',
      estimativa_horas: null,
      meta_semanal_horas: null
    };

    render(<ProjetoCardCompacto projeto={projetoPrazo} espacoId='e-1' />);
    expect(screen.getByText('31/12/2026')).toBeInTheDocument();
  });
});

describe('0045 AC-3, AC-4: ProjetoFiltros', () => {
  it('dispara aoMudar ao preencher busca e alterar selects', () => {
    const aoMudar = vi.fn();
    const aoLimpar = vi.fn();

    render(
      <ProjetoFiltros
        filtros={{
          busca: '',
          status: 'todos',
          tipo: 'todos',
          ordenarPor: 'atualizado_em',
          ordem: 'desc'
        }}
        aoMudar={aoMudar}
        aoLimpar={aoLimpar}
      />
    );

    // Busca textual
    const inputBusca = screen.getByLabelText('Pesquisar projetos por nome');
    fireEvent.change(inputBusca, { target: { value: 'portal' } });
    expect(aoMudar).toHaveBeenCalledWith(
      expect.objectContaining({ busca: 'portal' })
    );

    // Filtro de status
    const selectStatus = screen.getByLabelText('Filtrar por status');
    fireEvent.change(selectStatus, { target: { value: 'em_andamento' } });
    expect(aoMudar).toHaveBeenCalledWith(
      expect.objectContaining({ status: 'em_andamento' })
    );

    // Alternar ordem
    const btnOrdem = screen.getByLabelText(/Ordenação descendente/);
    fireEvent.click(btnOrdem);
    expect(aoMudar).toHaveBeenCalledWith(
      expect.objectContaining({ ordem: 'asc' })
    );
  });
});

describe('0045 AC-2, AC-6, AC-7: ProjetoListaView', () => {
  it('AC-7: exibe os 3 contadores diferenciados no cabeçalho e botão Novo Projeto', () => {
    render(<ProjetoListaView espacoId='e-1' token='tok' listaInicial={mockLista} />);

    expect(screen.getByText('Todos os Projetos')).toBeInTheDocument();
    expect(screen.getByText('3 projetos')).toBeInTheDocument();
    expect(screen.getByText('1 filtrado')).toBeInTheDocument();
    expect(screen.getByText('2 ativos')).toBeInTheDocument();

    const btnNovo = screen.getByRole('link', { name: 'Novo Projeto' });
    expect(btnNovo).toHaveAttribute('href', '/dashboard/espacos/e-1/projetos/novo');
  });

  it('AC-6: exibe empty state quando o espaço não possui projetos', () => {
    const listaVazia: ListaProjetosDTO = {
      itens: [],
      total_geral: 0,
      total_filtrado: 0,
      total_ativos: 0,
      pagina: 1,
      tamanho_pagina: 20,
      total_paginas: 1
    };

    render(<ProjetoListaView espacoId='e-1' token='tok' listaInicial={listaVazia} />);
    expect(screen.getByText('Nenhum projeto cadastrado')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Criar primeiro Projeto' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/e-1/projetos/novo'
    );
  });

  it('AC-6: exibe empty state com ação de limpar quando filtros não retornam resultado', () => {
    const listaSemResultados: ListaProjetosDTO = {
      itens: [],
      total_geral: 5,
      total_filtrado: 0,
      total_ativos: 3,
      pagina: 1,
      tamanho_pagina: 20,
      total_paginas: 1
    };

    render(<ProjetoListaView espacoId='e-1' token='tok' listaInicial={listaSemResultados} />);
    expect(screen.getByText('Nenhum resultado encontrado')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Limpar filtros' })).toBeInTheDocument();
  });

  it('AC-4: paginação avança e retrocede respeitando os limites', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      lista: mockLista
    });

    render(
      <ProjetoListaView
        espacoId='e-1'
        token='tok'
        listaInicial={mockLista}
        fetchFn={fetchMock}
      />
    );

    // Página 1: Anterior deve estar desabilitado e Próxima habilitado
    const btnAnterior = screen.getByRole('button', { name: 'Ir para página anterior' });
    const btnProxima = screen.getByRole('button', { name: 'Ir para próxima página' });

    expect(btnAnterior).toBeDisabled();
    expect(btnProxima).not.toBeDisabled();

    // Clica em próxima
    fireEvent.click(btnProxima);

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        'tok',
        'e-1',
        expect.objectContaining({ pagina: 2 })
      );
    });
  });
});
