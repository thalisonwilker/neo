import { DashboardShell } from '@/components/layout/dashboard-shell';
import { CriarEspacoProvider } from '@/features/espacos/components/criar-espaco-provider';
import { NeoAccessGuard } from '@/features/onboarding/components/neo-access-guard';
import { exigirSessao } from '@/features/auth/server-session';
import type { Metadata } from 'next';
import { cookies } from 'next/headers';

export const metadata: Metadata = {
  robots: {
    index: false,
    follow: false
  }
};

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  // Defense in depth: every /dashboard page also calls exigirSessao() itself,
  // because layouts don't always re-render when pages do.
  await exigirSessao();
  // Persisting the sidebar state in the cookie (aplicado somente dentro de um Espaço válido).
  const cookieStore = await cookies();
  const defaultOpen = cookieStore.get('sidebar_state')?.value === 'true';
  return (
    <NeoAccessGuard>
      <CriarEspacoProvider>
        <DashboardShell defaultSidebarOpen={defaultOpen}>{children}</DashboardShell>
      </CriarEspacoProvider>
    </NeoAccessGuard>
  );
}
