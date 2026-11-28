'use client';

import { usePathname } from 'next/navigation';
import type { CSSProperties, ReactNode } from 'react';

import { SidebarInset, SidebarProvider } from '@/components/ui/sidebar';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import AppSidebar from './app-sidebar';
import Header from './header';
import { resolverModoDoShell } from './shell-mode';

/**
 * Shell condicional do painel (spec 0041, AC-1, AC-2, AC-4, AC-5, AC-6):
 * exibe a sidebar apenas dentro de um Espaço válido e autorizado.
 */
export function DashboardShell({
  defaultSidebarOpen,
  children
}: {
  defaultSidebarOpen: boolean;
  children: ReactNode;
}) {
  const pathname = usePathname() ?? '';
  const usuario = useUsuarioNeo()?.usuario ?? null;
  const modo = resolverModoDoShell({ pathname, usuario });

  const pularParaConteudo = (
    <a
      href='#main-content'
      className='bg-background ring-ring sr-only rounded-md px-3 py-2 text-sm font-medium shadow focus:not-sr-only focus:absolute focus:top-2 focus:start-2 focus:z-50 focus:ring-2'
    >
      Pular para o conteúdo
    </a>
  );

  if (!modo.sidebarDisponivel) {
    return (
      <div className='bg-background flex h-dvh w-full min-w-0 flex-col overflow-hidden'>
        {pularParaConteudo}
        <Header comSidebar={false} />
        <main
          id='main-content'
          tabIndex={-1}
          data-slot='page-scroller'
          className='flex min-h-0 min-w-0 flex-1 flex-col overflow-x-hidden overflow-y-auto outline-none'
        >
          {children}
        </main>
      </div>
    );
  }

  return (
    <SidebarProvider
      defaultOpen={defaultSidebarOpen}
      className='h-dvh'
      style={{ '--sidebar-width-icon': '2.375rem' } as CSSProperties}
    >
      {pularParaConteudo}
      <AppSidebar espacoAtivo={modo.espacoAtivo} />
      <SidebarInset
        id='main-content'
        tabIndex={-1}
        className='md:ring-foreground/10 min-h-0 min-w-0 overflow-hidden outline-none md:ring-1'
      >
        <Header comSidebar />
        <div
          data-slot='page-scroller'
          className='flex min-h-0 min-w-0 flex-1 flex-col overflow-x-hidden overflow-y-auto'
        >
          {children}
        </div>
      </SidebarInset>
    </SidebarProvider>
  );
}
