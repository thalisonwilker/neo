import Link from 'next/link';

import { Breadcrumbs } from '../breadcrumbs';
import { Separator } from '../ui/separator';
import { SidebarToggle } from './sidebar-toggle';
import { UserMenu } from './user-menu';

/**
 * 0039 AC-4 e 0041 AC-2: cabeçalho no modo Espaço (apenas toggle da sidebar) ou no modo global
 * (marca NEO + trilha + menu do usuário, sem toggle de sidebar).
 */
export default function Header({ comSidebar = true }: { comSidebar?: boolean }) {
  return (
    <header className='flex h-14 shrink-0 items-center justify-between gap-3 border-b px-3 md:px-4'>
      <div className='flex min-w-0 flex-1 items-center'>
        {comSidebar ? (
          <SidebarToggle />
        ) : (
          <>
            <Link
              href='/dashboard/overview'
              aria-label='NEO — Início'
              className='focus-visible:ring-ring mr-1 flex items-center gap-2.5 rounded-md px-1 py-1 focus-visible:ring-2 focus-visible:outline-none'
            >
              <span
                aria-hidden='true'
                className='bg-primary text-primary-foreground grid size-8 flex-none place-items-center rounded-lg font-bold'
              >
                N
              </span>
              <span className='font-bold tracking-widest'>NEO</span>
            </Link>
            <Separator
              orientation='vertical'
              className='mr-3 ml-1.5 data-vertical:h-4 data-vertical:self-center'
            />
            <Breadcrumbs />
          </>
        )}
      </div>
      {!comSidebar ? <UserMenu variante='header' /> : null}
    </header>
  );
}
