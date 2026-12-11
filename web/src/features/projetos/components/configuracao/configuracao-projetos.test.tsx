import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { ConfiguracaoModuloProjetosDTO } from '@/lib/api';

import { ConfiguracaoAlertas } from './configuracao-alertas';
import { ConfiguracaoArquivamento } from './configuracao-arquivamento';
import { ConfiguracaoGeral } from './configuracao-geral';
import { ConfiguracaoPlanejamento } from './configuracao-planejamento';
import {
  ConfiguracaoModuloProjetosWrapper,
  ConfiguracaoProjetosView
} from './configuracao-projetos-view';
import { ConfiguracaoRecursos } from './configuracao-recursos';
import { ConfiguracaoVisibilidade } from './configuracao-visibilidade';

const mockGetToken = vi.fn().mockResolvedValue('fake-token');

vi.mock('@/features/auth/session', () => ({
  useAuth: () => ({
    getToken: mockGetToken
  })
}));

const mockUsuario = {
  usuario: {
    id: 'u1',
    nome_exibicao: 'Thalyson',
    primeiro_acesso_concluido: true,
    espacos: [
      {
        id: 'espaco-trabalho-1',
        nome: 'Trabalho Principal',
        tipo: 'trabalho' as const,
        meta_semanal: 30,
        agentes_sugeridos: false,
        projetos_ativos: 2,
        criado_em: '2026-01-01T00:00:00Z'
      },
      {
        id: 'espaco-estudos-1',
        nome: 'Meu Pessoal',
        tipo: 'estudos' as const,
        meta_semanal: 10,
        agentes_sugeridos: false,
        projetos_ativos: 0,
        criado_em: '2026-01-01T00:00:00Z'
      }
    ]
  },
  recarregar: vi.fn()
};

vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () => mockUsuario
}));

const mockToast = {
  success: vi.fn(),
  error: vi.fn()
};

vi.mock('sonner', () => ({
  toast: {
    success: (msg: string) => mockToast.success(msg),
    error: (msg: string) => mockToast.error(msg)
  }
}));

const CONFIG_MOCK: ConfiguracaoModuloProjetosDTO = {
  espaco_id: 'espaco-trabalho-1',
  padroes: {
    tipo: 'desenvolvimento_software',
    ciclo_vida: 'evolucao_continua',
    metodologia: 'kanban',
    prioridade: 'normal'
  },
  recursos_padrao: {
    tarefas: true,
    epicos: true,
    roadmap: true,
    controle_horas: true,
    documentacao: true,
    controle_financeiro: false,
    git_deploys: false,
    agentes_skills: false,
    workflows_automacoes: false
  },
  politica_carga_horaria: 'alerta',
  alertas: {
    ativo: true,
    dias_antecedencia: 7,
    alerta_prazo_proximo: true,
    alerta_prazo_vencido: true
  },
  visibilidade: {
    status_padrao: ['planejamento', 'em_andamento', 'pausado']
  },
  arquivamento: {
    ativo: false,
    dias_apos_conclusao: 30,
    dias_apos_cancelamento: 30,
    dias_inatividade: 90
  },
  balanco_carga_horaria: {
    meta_semanal_espaco: 30,
    horas_alocadas_projetos: 25,
    horas_disponiveis: 5,
    percentual_comprometimento: 83.3,
    em_sobrecarga: false,
    projetos_continuos_sem_meta: 1,
    politica: 'alerta'
  },
  criado_em: '2026-01-01T00:00:00Z',
  atualizado_em: '2026-01-01T00:00:00Z'
};

describe('0046 AC-2: ConfiguracaoGeral', () => {
  it('exibe campos padrões e permite edição', () => {
    const onChange = vi.fn();
    render(<ConfiguracaoGeral padroes={CONFIG_MOCK.padroes} onChange={onChange} />);

    expect(screen.getByText('Padrões de Novos Projetos')).toBeInTheDocument();
    expect(screen.getByLabelText('Tipo de Projeto Padrão')).toBeInTheDocument();
    expect(screen.getByLabelText('Ciclo de Vida Padrão')).toBeInTheDocument();
    expect(screen.getByLabelText('Metodologia Padrão')).toBeInTheDocument();
    expect(screen.getByLabelText('Prioridade Padrão')).toBeInTheDocument();
  });
});

describe('0046 AC-3: ConfiguracaoRecursos', () => {
  it('exibe os 9 módulos e dispara alteração ao alternar switches', () => {
    const onChange = vi.fn();
    render(<ConfiguracaoRecursos recursos={CONFIG_MOCK.recursos_padrao} onChange={onChange} />);

    expect(screen.getByText('Recursos Modulares Ativos por Padrão')).toBeInTheDocument();
    const switchTarefas = screen.getByLabelText('Ativar Tarefas por padrão');
    expect(switchTarefas).toBeInTheDocument();

    fireEvent.click(switchTarefas);
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({
        tarefas: false
      })
    );
  });
});

describe('0046 AC-4, AC-5: ConfiguracaoPlanejamento', () => {
  it('exibe indicadores operacionais, alerta de sobrecarga e seleção de política', () => {
    const onChangePolitica = vi.fn();
    const balancoSobrecarga = {
      ...CONFIG_MOCK.balanco_carga_horaria,
      horas_alocadas_projetos: 35,
      horas_disponiveis: -5,
      percentual_comprometimento: 116.7,
      em_sobrecarga: true,
      projetos_continuos_sem_meta: 2
    };

    render(
      <ConfiguracaoPlanejamento
        politica='alerta'
        balanco={balancoSobrecarga}
        onChangePolitica={onChangePolitica}
      />
    );

    expect(screen.getByText('30h')).toBeInTheDocument(); // meta
    expect(screen.getByText('35h')).toBeInTheDocument(); // alocadas
    expect(screen.getByText('-5h')).toBeInTheDocument(); // saldo negativo
    expect(screen.getAllByText('Sobrecarga').length).toBeGreaterThan(0);
    expect(
      screen.getByText(/2 projetos contínuos ativos não possuem meta semanal/i)
    ).toBeInTheDocument();

    const radioRestritiva = screen.getByRole('radio', { name: /Restritiva/i });
    fireEvent.click(radioRestritiva);
    expect(onChangePolitica).toHaveBeenCalledWith('restritiva');
  });
});

describe('0046 AC-6: ConfiguracaoAlertas', () => {
  it('permite alternar alerta e configurar antecedência', () => {
    const onChange = vi.fn();
    render(<ConfiguracaoAlertas alertas={CONFIG_MOCK.alertas} onChange={onChange} />);

    expect(screen.getByText('Alertas de Prazos de Vencimento')).toBeInTheDocument();
    const switchAtivo = screen.getByRole('switch', { name: /Ativar alertas de prazo/i });
    expect(switchAtivo).toBeInTheDocument();

    fireEvent.click(switchAtivo);
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({
        ativo: false
      })
    );
  });

  it('permite alternar switches de prazo próximo e vencido e digitar dias personalizados', () => {
    const onChange = vi.fn();
    const alertasCustom = {
      ...CONFIG_MOCK.alertas,
      ativo: true,
      dias_antecedencia: 12
    };

    render(<ConfiguracaoAlertas alertas={alertasCustom} onChange={onChange} />);

    const checkProximo = screen.getByRole('switch', {
      name: /alertar para projetos com prazo próximo/i
    });
    fireEvent.click(checkProximo);
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ alerta_prazo_proximo: false }));

    const checkVencido = screen.getByRole('switch', {
      name: /alertar para projetos com prazo vencido/i
    });
    fireEvent.click(checkVencido);
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ alerta_prazo_vencido: false }));

    const inputDias = screen.getByLabelText(/Dias personalizados/i);
    fireEvent.change(inputDias, { target: { value: '20' } });
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ dias_antecedencia: 20 }));
  });
});

describe('0046 AC-7: ConfiguracaoVisibilidade', () => {
  it('exibe checkboxes e impede desmarcar o último status restante', () => {
    const onChange = vi.fn();
    const { rerender } = render(
      <ConfiguracaoVisibilidade
        visibilidade={{ status_padrao: ['em_andamento'] }}
        onChange={onChange}
      />
    );

    const checkEmAndamento = screen.getByRole('checkbox', {
      name: /Exibir projetos com status Em andamento por padrão/i
    });
    expect(checkEmAndamento).toHaveAttribute('aria-disabled', 'true');

    rerender(
      <ConfiguracaoVisibilidade
        visibilidade={{ status_padrao: ['planejamento', 'em_andamento'] }}
        onChange={onChange}
      />
    );
    const checkPlanejamento = screen.getByRole('checkbox', {
      name: /Exibir projetos com status Planejamento por padrão/i
    });
    expect(checkPlanejamento).not.toHaveAttribute('aria-disabled', 'true');
    fireEvent.click(checkPlanejamento);
    expect(onChange).toHaveBeenCalledWith({
      status_padrao: ['em_andamento']
    });

    // Clicar para adicionar um novo status
    const checkConcluido = screen.getByRole('checkbox', {
      name: /Exibir projetos com status Concluído por padrão/i
    });
    fireEvent.click(checkConcluido);
    expect(onChange).toHaveBeenCalledWith({
      status_padrao: ['planejamento', 'em_andamento', 'concluido']
    });
  });
});

describe('0046 AC-8: ConfiguracaoArquivamento', () => {
  it('exibe política de retenção sem deletar dados', () => {
    const onChange = vi.fn();
    render(
      <ConfiguracaoArquivamento arquivamento={CONFIG_MOCK.arquivamento} onChange={onChange} />
    );

    expect(screen.getByText('Política de Arquivamento de Projetos')).toBeInTheDocument();
    const switchAtivo = screen.getByRole('switch', { name: /Ativar arquivamento automático/i });
    fireEvent.click(switchAtivo);
    expect(onChange).toHaveBeenCalledWith(
      expect.objectContaining({
        ativo: true
      })
    );
  });

  it('permite editar dias de conclusão, cancelamento e inatividade quando ativo', () => {
    const onChange = vi.fn();
    const arquivamentoAtivo = {
      ...CONFIG_MOCK.arquivamento,
      ativo: true
    };
    render(<ConfiguracaoArquivamento arquivamento={arquivamentoAtivo} onChange={onChange} />);

    const inputConclusao = screen.getByLabelText(/Dias após conclusão/i);
    fireEvent.change(inputConclusao, { target: { value: '45' } });
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ dias_apos_conclusao: 45 }));

    const inputCancelamento = screen.getByLabelText(/Dias após cancelamento/i);
    fireEvent.change(inputCancelamento, { target: { value: '60' } });
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ dias_apos_cancelamento: 60 }));

    const inputInatividade = screen.getByLabelText(/Dias de inatividade/i);
    fireEvent.change(inputInatividade, { target: { value: '120' } });
    expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ dias_inatividade: 120 }));
  });
});

describe('0046 AC-1, AC-9, AC-10: ConfiguracaoProjetosView e Wrapper', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('salva configurações com sucesso ao clicar no botão', async () => {
    const mockResponse = new Response(JSON.stringify(CONFIG_MOCK), {
      status: 200,
      headers: { 'Content-Type': 'application/json' }
    });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockResponse));

    render(
      <ConfiguracaoProjetosView espacoId='espaco-trabalho-1' configuracaoInicial={CONFIG_MOCK} />
    );

    const btnSalvar = screen.getByRole('button', { name: /Salvar preferências/i });
    fireEvent.click(btnSalvar);

    await waitFor(() => {
      expect(mockToast.success).toHaveBeenCalledWith('Configurações salvas com sucesso!');
    });
  });

  it('exibe erro retornado pela API ao falhar salvamento', async () => {
    const mockResponse = new Response(
      JSON.stringify({ erro: 'sobrecarga_de_horas', mensagem: 'Espaço em sobrecarga.' }),
      { status: 422, headers: { 'Content-Type': 'application/json' } }
    );
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockResponse));

    render(
      <ConfiguracaoProjetosView espacoId='espaco-trabalho-1' configuracaoInicial={CONFIG_MOCK} />
    );

    const btnSalvar = screen.getByRole('button', { name: /Salvar preferências/i });
    fireEvent.click(btnSalvar);

    await waitFor(() => {
      expect(mockToast.error).toHaveBeenCalledWith('Espaço em sobrecarga.');
    });
  });

  it('exibe mensagem amigável de erro ao ocorrer falha de rede', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('Network error')));

    render(
      <ConfiguracaoProjetosView espacoId='espaco-trabalho-1' configuracaoInicial={CONFIG_MOCK} />
    );

    const btnSalvar = screen.getByRole('button', { name: /Salvar preferências/i });
    fireEvent.click(btnSalvar);

    await waitFor(() => {
      expect(mockToast.error).toHaveBeenCalledWith('Não foi possível falar com o Neo agora');
    });
  });

  it('permite alternar entre as 6 abas de navegação', () => {
    render(
      <ConfiguracaoProjetosView espacoId='espaco-trabalho-1' configuracaoInicial={CONFIG_MOCK} />
    );

    const tabRecursos = screen.getByRole('tab', { name: /Recursos/i });
    fireEvent.click(tabRecursos);
    expect(screen.getByText('Recursos Modulares Ativos por Padrão')).toBeInTheDocument();

    const tabPlanejamento = screen.getByRole('tab', { name: /Planejamento/i });
    fireEvent.click(tabPlanejamento);
    expect(screen.getByText('Balanceamento de Carga Horária Semanal')).toBeInTheDocument();

    const tabAlertas = screen.getByRole('tab', { name: /Alertas/i });
    fireEvent.click(tabAlertas);
    expect(screen.getByText('Alertas de Prazos de Vencimento')).toBeInTheDocument();

    const tabVisibilidade = screen.getByRole('tab', { name: /Visibilidade/i });
    fireEvent.click(tabVisibilidade);
    expect(screen.getByText('Visibilidade Padrão na Listagem')).toBeInTheDocument();

    const tabArquivamento = screen.getByRole('tab', { name: /Arquivamento/i });
    fireEvent.click(tabArquivamento);
    expect(screen.getByText('Política de Arquivamento de Projetos')).toBeInTheDocument();
  });

  it('exibe erro neutro de espaço não encontrado para id inexistente', () => {
    render(<ConfiguracaoModuloProjetosWrapper espacoId='espaco-fantasma' />);
    expect(screen.getByText(/Espaço não encontrado/i)).toBeInTheDocument();
  });

  it('bloqueia acesso para espaço do tipo estudos', () => {
    render(<ConfiguracaoModuloProjetosWrapper espacoId='espaco-estudos-1' />);
    expect(
      screen.getByText(/Projetos disponíveis apenas em Espaços de Trabalho/i)
    ).toBeInTheDocument();
  });

  it('renderiza view com configuração inicial carregada', () => {
    render(
      <ConfiguracaoModuloProjetosWrapper
        espacoId='espaco-trabalho-1'
        configuracaoInicial={CONFIG_MOCK}
      />
    );
    expect(screen.getByText('Configurações de Projetos')).toBeInTheDocument();
  });

  it('carrega configurações via API de forma assíncrona quando não fornecidas inicialmente', async () => {
    const mockResponse = new Response(JSON.stringify(CONFIG_MOCK), {
      status: 200,
      headers: { 'Content-Type': 'application/json' }
    });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockResponse));

    render(<ConfiguracaoModuloProjetosWrapper espacoId='espaco-trabalho-1' />);

    await waitFor(() => {
      expect(screen.getByText('Configurações de Projetos')).toBeInTheDocument();
    });
  });

  it('exibe alerta de erro quando busca na API falha no carregamento', async () => {
    const mockResponse = new Response(
      JSON.stringify({ erro: 'erro_interno', mensagem: 'Falha interna ao carregar' }),
      { status: 500, headers: { 'Content-Type': 'application/json' } }
    );
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(mockResponse));

    render(<ConfiguracaoModuloProjetosWrapper espacoId='espaco-trabalho-1' />);

    await waitFor(() => {
      expect(screen.getByText('Falha interna ao carregar')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Tentar novamente/i })).toBeInTheDocument();
    });
  });
});
