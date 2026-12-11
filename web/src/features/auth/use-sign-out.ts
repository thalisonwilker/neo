'use client';

import { SIGN_IN_PATH } from './access';
import { sair } from './api';

/** Texto do item de saída no menu do usuário. */
export const SIGN_OUT_LABEL = 'Sair';

/** 0052 AC-7: revoga a Sessão no servidor e recarrega na tela de entrada. */
export function useSignOut() {
  return async () => {
    await sair();
    window.location.assign(SIGN_IN_PATH);
  };
}
