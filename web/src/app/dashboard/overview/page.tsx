import { exigirSessao } from '@/features/auth/server-session';
import type { Metadata } from 'next';

import { HomeView } from '@/features/home/components/home-view';

export const metadata: Metadata = {
  title: 'Início | NEO'
};

/** Página inicial do painel (spec 0038), destino pós-login. */
export default async function InicioPage() {
  await exigirSessao();
  return <HomeView />;
}
