'use client';

import { useUser } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';

import { Icons } from '@/components/icons';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu';
import { SidebarMenu, SidebarMenuButton, SidebarMenuItem } from '@/components/ui/sidebar';
import { UserAvatarProfile } from '@/components/user-avatar-profile';
import { MINHA_CONTA_PATH } from '@/config/nav-config';
import { SIGN_OUT_LABEL, useSignOut } from '@/features/auth/use-sign-out';

/** 0039 AC-3 e 0041 AC-2: menu do usuário reutilizável para o cabeçalho global e o rodapé da sidebar. */
export function UserMenu({ variante }: { variante: 'sidebar' | 'header' }) {
  const { user } = useUser();
  const signOut = useSignOut();
  const router = useRouter();

  const conteudo = (
    <DropdownMenuContent
      className='min-w-56 rounded-lg'
      side={variante === 'sidebar' ? 'right' : 'bottom'}
      align='end'
      sideOffset={variante === 'sidebar' ? 4 : 6}
    >
      <DropdownMenuGroup>
        <DropdownMenuLabel className='p-0 font-normal'>
          <div className='px-1 py-1.5'>
            {user && <UserAvatarProfile className='size-8 rounded-lg' showInfo user={user} />}
          </div>
        </DropdownMenuLabel>
      </DropdownMenuGroup>
      <DropdownMenuSeparator />
      <DropdownMenuGroup>
        <DropdownMenuItem onClick={() => router.push(MINHA_CONTA_PATH)}>
          <Icons.account />
          Minha conta
        </DropdownMenuItem>
      </DropdownMenuGroup>
      <DropdownMenuSeparator />
      <DropdownMenuItem onClick={signOut}>
        <Icons.logout aria-hidden />
        {SIGN_OUT_LABEL}
      </DropdownMenuItem>
    </DropdownMenuContent>
  );

  if (variante === 'header') {
    return (
      <DropdownMenu>
        <DropdownMenuTrigger
          render={
            <Button
              type='button'
              variant='ghost'
              size='sm'
              aria-label='Menu do usuário'
              className='h-9 gap-2 px-2'
            />
          }
        >
          <UserAvatarProfile className='size-7 rounded-lg' user={user ?? null} />
          {user?.fullName ? (
            <span className='hidden max-w-36 truncate text-sm font-medium sm:inline'>
              {user.fullName}
            </span>
          ) : null}
          <Icons.chevronsUpDown className='text-muted-foreground size-4' aria-hidden />
        </DropdownMenuTrigger>
        {conteudo}
      </DropdownMenu>
    );
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger
            render={
              <SidebarMenuButton
                size='lg'
                className='data-popup-open:bg-sidebar-accent data-popup-open:text-sidebar-accent-foreground'
              />
            }
          >
            {user && <UserAvatarProfile className='size-8 rounded-lg' showInfo user={user} />}
            <Icons.chevronsUpDown className='text-muted-foreground ml-auto size-4' />
          </DropdownMenuTrigger>
          {conteudo}
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
  );
}
