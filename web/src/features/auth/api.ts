import { getNeoApiBaseUrl, type ErroApiDTO } from '@/lib/api';

export type ResultadoConta = { ok: true } | { ok: false; status: number; erro: ErroApiDTO };

const INDISPONIVEL: ErroApiDTO = {
  erro: 'api_indisponivel',
  mensagem: 'Não foi possível falar com o Neo agora'
};

async function enviar(caminho: string, corpo?: object): Promise<ResultadoConta> {
  try {
    const res = await fetch(`${getNeoApiBaseUrl()}/v1/auth/${caminho}`, {
      method: 'POST',
      headers: corpo ? { 'Content-Type': 'application/json' } : undefined,
      body: corpo ? JSON.stringify(corpo) : undefined
    });
    if (res.ok) return { ok: true };
    const erro = (await res.json().catch(() => null)) as ErroApiDTO | null;
    return {
      ok: false,
      status: res.status,
      erro: erro?.mensagem ? erro : INDISPONIVEL
    };
  } catch {
    return { ok: false, status: 503, erro: INDISPONIVEL };
  }
}

export const cadastrar = (email: string, senha: string) => enviar('cadastro', { email, senha });
export const entrar = (email: string, senha: string) => enviar('entrar', { email, senha });
export const sair = () => enviar('sair');
export const confirmarEmail = (token: string, senha: string) =>
  enviar('confirmar-email', { token, senha });
export const pedirNovaSenha = (email: string) => enviar('esqueci-senha', { email });
export const redefinirSenha = (token: string, senha: string) =>
  enviar('redefinir-senha', { token, senha });
export const trocarSenha = (senha_atual: string, senha_nova: string) =>
  enviar('trocar-senha', { senha_atual, senha_nova });
