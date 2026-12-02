import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import type { EspacoDTO, ProjetoDTO, UsuarioDTO } from '@/lib/api';

const mocks = vi.hoisted(() => ({
  pathname: '/dashboard/espacos/t1/projetos/novo',
  push: vi.fn(),
  replace: vi.fn(),
  recarregar: vi.fn(),
  getToken: vi.fn(),
  criarProjeto: vi.fn(),
  toastSuccess: vi.fn(),
  usuario: null as UsuarioDTO | null
}));

vi.mock('@clerk/nextjs', () => ({
  useAuth: () => ({ getToken: mocks.getToken }),
  useClerk: () => ({ signOut: vi.fn() }),
  useUser: () => ({
    user: { fullName: 'Thalyson', imageUrl: '', emailAddresses: [{ emailAddress: 'd@neo.app' }] }
  })
}));
vi.mock('next/navigation', () => ({
  usePathname: () => mocks.pathname,
  useRouter: () => ({ push: mocks.push, replace: mocks.replace })
}));
vi.mock('sonner', () => ({
  toast: { success: mocks.toastSuccess }
}));
vi.mock('@/features/onboarding/components/neo-access-guard', () => ({
  useUsuarioNeo: () =>
    mocks.usuario ? { usuario: mocks.usuario, recarregar: mocks.recarregar } : null
}));
vi.mock('@/lib/api', async (importOriginal) => {
  const atual = await importOriginal<typeof import('@/lib/api')>();
  return {
    ...atual,
    criarProjeto: mocks.criarProjeto
  };
});

import { CriarProjetoView } from './criar-projeto-wizard';

const espacoTrabalho: EspacoDTO = {
  id: 't1',
  nome: 'Neo',
  tipo: 'trabalho',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false,
  projetos_ativos: 0
};

const espacoEstudos: EspacoDTO = {
  id: 'e1',
  nome: 'Faculdade',
  tipo: 'estudos',
  criado_em: '2026-11-28T10:00:00Z',
  meta_semanal: 10,
  agentes_sugeridos: false,
  projetos_ativos: 0
};

const projetoCriadoMock = (parcial: Partial<ProjetoDTO> = {}): ProjetoDTO => ({
  id: 'p1',
  espaco_id: 't1',
  criado_por_usuario_id: 'u1',
  nome: 'Neo ERP',
  descricao: null,
  objetivo: null,
  tipo: 'desenvolvimento_software',
  ciclo_vida: 'evolucao_continua',
  status: 'planejamento',
  prioridade: 'normal',
  metodologia: 'kanban',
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
  },
  ...parcial
});

beforeEach(() => {
  mocks.getToken.mockResolvedValue('tok');
  mocks.usuario = {
    id: 'u1',
    email: 'd@neo.app',
    nome_exibicao: 'Thalyson',
    primeiro_acesso_concluido: true,
    espacos: [espacoTrabalho, espacoEstudos]
  };
  mocks.push.mockReset();
  mocks.recarregar.mockReset();
  mocks.criarProjeto.mockReset();
  mocks.toastSuccess.mockReset();
});

describe('0044 AC-1 a AC-7: jornada de cadastro de Projeto em 4 etapas', () => {
  it('AC-1: bloqueia tipos não suportados e trata Espaço inexistente de forma neutra', () => {
    const { rerender } = render(<CriarProjetoView espacoId='inexistente' />);
    expect(screen.getByRole('heading', { name: 'Espaço não encontrado' })).toBeInTheDocument();

    rerender(<CriarProjetoView espacoId='e1' />);
    expect(
      screen.getByText('Projetos disponíveis apenas em Espaços de Trabalho e Pessoal')
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Voltar ao Espaço' })).toHaveAttribute(
      'href',
      '/dashboard/espacos/e1'
    );
  });

  it('AC-2 e AC-7: valida nome, cria Projeto apenas com nome, aplica padrões e redireciona', async () => {
    let resolver: ((v: unknown) => void) | undefined;
    mocks.criarProjeto.mockReturnValue(
      new Promise((r) => {
        resolver = r;
      })
    );

    render(<CriarProjetoView espacoId='t1' />);
    expect(screen.getByText('Espaço: Neo')).toBeInTheDocument();

    const navEtapas = screen.getByRole('navigation', { name: 'Etapas do cadastro' });
    expect(within(navEtapas).getAllByRole('button')).toHaveLength(4);

    // Tenta avançar sem nome -> bloqueia com erro.
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('Informe o nome do projeto.')).toBeInTheDocument();

    // Informa apenas o nome e percorre as 4 etapas.
    fireEvent.change(screen.getByLabelText(/Nome do Projeto/i), {
      target: { value: '  Neo ERP  ' }
    });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('Etapa 02 — Planejamento')).toBeInTheDocument();
    expect(screen.getByText('Sugerido')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('Etapa 03 — Configuração de recursos')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('Etapa 04 — Revisão e criação')).toBeInTheDocument();
    expect(screen.getByText('Neo ERP')).toBeInTheDocument();

    // Clique duplo não dispara duas requisições simultâneas.
    const btnCriar = screen.getByRole('button', { name: 'Criar Projeto' });
    fireEvent.click(btnCriar);
    fireEvent.click(btnCriar);
    await waitFor(() => expect(mocks.criarProjeto).toHaveBeenCalledTimes(1));

    const [, espacoId, payload, chave] = mocks.criarProjeto.mock.calls[0];
    expect(espacoId).toBe('t1');
    expect(payload).toMatchObject({
      nome: 'Neo ERP',
      tipo: 'desenvolvimento_software',
      ciclo_vida: 'evolucao_continua',
      prioridade: 'normal',
      metodologia: 'kanban'
    });
    expect(typeof chave).toBe('string');

    resolver?.({ ok: true, status: 201, projeto: projetoCriadoMock() });
    await waitFor(() =>
      expect(mocks.push).toHaveBeenCalledWith('/dashboard/espacos/t1/projetos/p1')
    );
    expect(mocks.toastSuccess).toHaveBeenCalledWith('Projeto criado com sucesso.');
    expect(mocks.recarregar).toHaveBeenCalledTimes(1);
  });

  it('AC-3 e AC-4: adapta ciclo de vida, valida datas/horas, altera recursos e preserva dados ao voltar', () => {
    render(<CriarProjetoView espacoId='t1' />);

    fireEvent.change(screen.getByLabelText(/Nome do Projeto/i), { target: { value: 'Campanha' } });
    fireEvent.click(screen.getByRole('radio', { name: /Marketing/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));

    // Marketing sugere Prazo definido -> exibe Prazo final e não Meta semanal.
    expect(screen.getByLabelText('Prazo final (opcional)')).toBeInTheDocument();
    expect(screen.queryByLabelText('Meta semanal de horas (opcional)')).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Data de início (opcional)'), {
      target: { value: '2026-12-20' }
    });
    fireEvent.change(screen.getByLabelText('Prazo final (opcional)'), {
      target: { value: '2026-12-10' }
    });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(
      screen.getByText('O prazo final não pode ser anterior à data de início.')
    ).toBeInTheDocument();

    // Troca para Evolução contínua e testa meta semanal > 168.
    fireEvent.click(screen.getByRole('radio', { name: /Evolução contínua/i }));
    expect(screen.getByLabelText('Meta semanal de horas (opcional)')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Meta semanal de horas (opcional)'), {
      target: { value: '200' }
    });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('A meta semanal deve estar entre 0 e 168 horas.')).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText('Meta semanal de horas (opcional)'), {
      target: { value: '15' }
    });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));

    // Etapa 03: defaults 5 ligados, 4 desligados e alternância sem Git.
    expect(screen.getByRole('switch', { name: 'Tarefas' })).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByRole('switch', { name: 'Git e Deploys' })).toHaveAttribute(
      'aria-checked',
      'false'
    );
    fireEvent.click(screen.getByRole('switch', { name: 'Git e Deploys' }));
    expect(screen.getByRole('switch', { name: 'Git e Deploys' })).toHaveAttribute(
      'aria-checked',
      'true'
    );

    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    expect(screen.getByText('Git e Deploys: Ativado')).toBeInTheDocument();

    // Volta via revisão e preserva dados.
    fireEvent.click(screen.getByRole('button', { name: 'Editar Identificação' }));
    expect(screen.getByLabelText(/Nome do Projeto/i)).toHaveValue('Campanha');
  });

  it('AC-2 e AC-5: preserva dados em erro da API, regenera chave ao mudar dados e confirma cancelamento', async () => {
    mocks.criarProjeto
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        erro: { erro: 'api_indisponivel', mensagem: 'Serviço offline.' }
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        projeto: projetoCriadoMock({ nome: 'Portal V2' })
      });

    render(<CriarProjetoView espacoId='t1' />);
    fireEvent.change(screen.getByLabelText(/Nome do Projeto/i), { target: { value: 'Portal' } });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));

    fireEvent.click(screen.getByRole('button', { name: 'Criar Projeto' }));
    await waitFor(() => expect(screen.getByText('Serviço offline.')).toBeInTheDocument());
    const primeiraChave = mocks.criarProjeto.mock.calls[0][3];

    // Altera dados após erro -> deve gerar nova chave na próxima tentativa.
    fireEvent.click(screen.getByRole('button', { name: 'Editar Identificação' }));
    fireEvent.change(screen.getByLabelText(/Nome do Projeto/i), { target: { value: 'Portal V2' } });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: 'Criar Projeto' }));

    await waitFor(() => expect(mocks.criarProjeto).toHaveBeenCalledTimes(2));
    const segundaChave = mocks.criarProjeto.mock.calls[1][3];
    expect(segundaChave).not.toBe(primeiraChave);

    // Testar cancelamento com alterações abre diálogo de confirmação.
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(screen.getByText('Abandonar alterações não salvas?')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Descartar e sair' }));
    expect(mocks.push).toHaveBeenCalledWith('/dashboard/espacos/t1');
  });

  it('AC-2 e AC-5: preenche descrição, objetivo, estimativa, navega por Voltar/Stepper e trata 409/422 e cancelar limpo', async () => {
    mocks.criarProjeto
      .mockResolvedValueOnce({
        ok: false,
        status: 409,
        erro: { erro: 'idempotencia_conflitante', mensagem: 'Chave conflitante.' }
      })
      .mockResolvedValueOnce({
        ok: false,
        status: 422,
        erro: { erro: 'dados_invalidos', mensagem: 'Nome inválido no servidor.', campo: 'nome' }
      });

    render(<CriarProjetoView espacoId='t1' />);
    // Cancelar sem alterações navega diretamente.
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(mocks.push).toHaveBeenCalledWith('/dashboard/espacos/t1');

    fireEvent.change(screen.getByLabelText(/Nome do Projeto/i), { target: { value: 'API Core' } });
    fireEvent.change(screen.getByLabelText(/Descrição/i), { target: { value: 'Backend REST' } });
    fireEvent.change(screen.getByLabelText(/Objetivo/i), { target: { value: 'Escalar API' } });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));

    fireEvent.change(screen.getByLabelText('Estimativa total de horas (opcional)'), {
      target: { value: '80' }
    });
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Voltar$/i }));
    expect(screen.getByText('Etapa 02 — Planejamento')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));
    fireEvent.click(screen.getByRole('button', { name: /Avançar/i }));

    expect(screen.getByText('Backend REST')).toBeInTheDocument();
    expect(screen.getByText('Escalar API')).toBeInTheDocument();
    expect(screen.getByText('80h')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Criar Projeto' }));
    await waitFor(() => expect(screen.getByText('Chave conflitante.')).toBeInTheDocument());

    fireEvent.click(screen.getByRole('button', { name: 'Criar Projeto' }));
    await waitFor(() => expect(screen.getByText('Nome inválido no servidor.')).toBeInTheDocument());
  });
});
