import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { metadata as signInMetadata } from '@/app/auth/sign-in/page';
import { metadata as signUpMetadata } from '@/app/auth/sign-up/page';
import ConfirmarEmailView from './confirmar-email-view';
import EsqueciSenhaView from './esqueci-senha-view';
import RedefinirSenhaView from './redefinir-senha-view';
import SignInViewPage from './sign-in-view';
import SignUpViewPage from './sign-up-view';

const PHRASE = 'Compreenda seus sistemas. Seja dono das suas escolhas.';
const SENHA = 'senha-de-teste-123';

const fetchMock = vi.fn();
const assign = vi.fn();

beforeEach(() => {
  fetchMock.mockReset().mockResolvedValue(new Response(null, { status: 204 }));
  assign.mockReset();
  vi.stubGlobal('fetch', fetchMock);
  vi.stubGlobal('location', { assign, hash: '#token=tok-do-link' });
});

afterEach(() => vi.unstubAllGlobals());

const preencher = (rotulo: string, valor: string) =>
  fireEvent.change(screen.getByLabelText(rotulo), { target: { value: valor } });
const clicar = (nome: string) => fireEvent.click(screen.getByRole('button', { name: nome }));
const pedido = () => {
  const [url, init] = fetchMock.mock.calls[0];
  return { url, corpo: JSON.parse(init.body) };
};
const erro = (status: number, mensagem: string, campo?: string) =>
  new Response(JSON.stringify({ erro: 'x', mensagem, campo }), { status });

describe('0052 AC-12: telas de conta', () => {
  it('0052 AC-12: entrar envia e-mail e senha e segue para o destino', async () => {
    render(<SignInViewPage redirectUrl='/dashboard/overview' />);
    expect(screen.getByText(PHRASE)).toBeInTheDocument();
    preencher('E-mail', 'dev@neo.app');
    preencher('Senha', SENHA);
    clicar('Entrar');

    await waitFor(() => expect(assign).toHaveBeenCalledWith('/dashboard/overview'));
    expect(pedido()).toEqual({
      url: '/api/neo/v1/auth/entrar',
      corpo: { email: 'dev@neo.app', senha: SENHA }
    });
  });

  it('0052 AC-4: mostra o erro de credenciais sem sair da tela', async () => {
    fetchMock.mockResolvedValue(erro(401, 'E-mail ou senha inválidos.'));
    render(<SignInViewPage redirectUrl='/dashboard/overview' />);
    preencher('E-mail', 'dev@neo.app');
    preencher('Senha', SENHA);
    clicar('Entrar');

    expect(await screen.findByRole('alert')).toHaveTextContent('E-mail ou senha inválidos.');
    expect(assign).not.toHaveBeenCalled();
  });

  it('0052 AC-1: cadastro mostra o erro no campo e depois o aviso de e-mail', async () => {
    fetchMock.mockResolvedValueOnce(erro(422, 'Senha curta demais.', 'senha'));
    render(<SignUpViewPage />);
    preencher('E-mail', 'dev@neo.app');
    preencher('Senha', SENHA);
    clicar('Criar conta');

    expect(await screen.findByRole('alert')).toHaveTextContent('Senha curta demais.');
    expect(screen.getByLabelText('Senha')).toHaveAttribute('aria-invalid', 'true');

    clicar('Criar conta');
    expect(await screen.findByText('Verifique seu e-mail')).toBeInTheDocument();
  });

  it('0052 AC-3: confirmar o e-mail envia o token do link e a senha', async () => {
    render(<ConfirmarEmailView />);
    preencher('Senha', SENHA);
    clicar('Confirmar meu e-mail');

    expect(await screen.findByText('E-mail confirmado')).toBeInTheDocument();
    expect(pedido()).toEqual({
      url: '/api/neo/v1/auth/confirmar-email',
      corpo: { token: 'tok-do-link', senha: SENHA }
    });
  });

  it('0052 AC-3: senha errada aparece no campo e oferece criar outra', async () => {
    fetchMock.mockResolvedValue(erro(422, 'A senha está incorreta.', 'senha'));
    render(<ConfirmarEmailView />);
    preencher('Senha', SENHA);
    clicar('Confirmar meu e-mail');

    expect(await screen.findByRole('alert')).toHaveTextContent('A senha está incorreta.');
    expect(screen.getByRole('link', { name: 'Crie uma senha nova' })).toHaveAttribute(
      'href',
      '/auth/esqueci-senha'
    );
  });

  it('0052 AC-8: esqueci a senha responde sem revelar a conta', async () => {
    render(<EsqueciSenhaView />);
    preencher('E-mail', 'dev@neo.app');
    clicar('Enviar link');

    expect(await screen.findByText(/Se houver uma conta/)).toBeInTheDocument();
  });

  it('0052 AC-9: redefinir envia o token e a senha nova', async () => {
    render(<RedefinirSenhaView />);
    preencher('Senha nova', SENHA);
    clicar('Salvar senha');

    expect(await screen.findByText('Senha alterada')).toBeInTheDocument();
    expect(pedido().corpo).toEqual({ token: 'tok-do-link', senha: SENHA });
  });

  it('0052 AC-12: falha de rede aparece em português', async () => {
    fetchMock.mockRejectedValue(new Error('offline'));
    render(<EsqueciSenhaView />);
    preencher('E-mail', 'dev@neo.app');
    clicar('Enviar link');

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Não foi possível falar com o Neo agora'
    );
  });
});

describe('AC-9: títulos das páginas em português', () => {
  it('AC-9: entrada e cadastro têm título e descrição em pt-BR', () => {
    expect(signInMetadata.title).toBe('Entrar | NEO');
    expect(signUpMetadata.title).toBe('Cadastrar | NEO');
    expect(String(signInMetadata.description)).toMatch(/painel/i);
    expect(String(signUpMetadata.description)).toMatch(/painel/i);
  });
});
