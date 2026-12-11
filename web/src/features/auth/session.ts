/** Nome do cookie HttpOnly emitido pela API (0052). */
export const COOKIE_DE_SESSAO = 'neo_sessao';

/**
 * A Sessão viaja no cookie, que o navegador envia sozinho. `getToken` só mantém a assinatura
 * que as telas e os clientes de API já usam; o valor não é enviado nem concede acesso.
 */
const MARCADOR_DE_SESSAO = 'cookie';
const getToken = async (): Promise<string | null> => MARCADOR_DE_SESSAO;
const SESSAO = { isLoaded: true, getToken };

export function useAuth() {
  return SESSAO;
}
