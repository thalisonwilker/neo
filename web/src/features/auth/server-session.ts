import { cookies } from 'next/headers';
import { redirect } from 'next/navigation';

import { SIGN_IN_PATH } from './access';
import { COOKIE_DE_SESSAO } from './session';

export async function temSessao(): Promise<boolean> {
  return Boolean((await cookies()).get(COOKIE_DE_SESSAO)?.value);
}

/** Segunda camada de proteção; quem valida a Sessão de fato é a API. */
export async function exigirSessao(): Promise<void> {
  if (!(await temSessao())) redirect(SIGN_IN_PATH);
}
