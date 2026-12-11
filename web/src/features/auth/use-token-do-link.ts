'use client';

import { useSyncExternalStore } from 'react';

const assinar = (aoMudar: () => void) => {
  window.addEventListener('hashchange', aoMudar);
  return () => window.removeEventListener('hashchange', aoMudar);
};

const lerToken = () => new URLSearchParams(window.location.hash.slice(1)).get('token') ?? '';

/** O token vem no fragmento (#token=), que o navegador não envia ao servidor. */
export function useTokenDoLink(): string {
  return useSyncExternalStore(assinar, lerToken, () => '');
}
