'use client';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar
} from '@/components/ui/sidebar';
import { navItems } from '@/config/nav-config';
import { useCriarEspaco } from '@/features/espacos/components/criar-espaco-provider';
import { IconeDoTipoEspaco } from '@/features/espacos/components/icone-do-tipo';
import { rotaDoEspaco } from '@/features/espacos/perfis';
import { ordenarEspacos } from '@/features/home/home-rules';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import type { EspacoDTO } from '@/lib/api';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icons } from '../icons';
import { UserMenu } from './user-menu';

const itemClass =
  'text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground data-active:bg-sidebar-accent data-active:font-medium data-active:text-sidebar-accent-foreground data-active:hover:bg-sidebar-accent [&>svg]:text-sidebar-foreground/60 data-active:[&>svg:first-child]:text-sidebar-primary';
// 4px horizontal padding on the icon rail lets 32px buttons fit the 2.375rem rail
const railPadding = 'group-data-[collapsible=icon]:px-1';

const isActivePath = (pathname: string, url: string) =>
  pathname === url || pathname.startsWith(`${url}/`);

/** 0039 AC-2: marca NEO no topo do menu lateral. */
function MarcaNeo() {
  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton
          size='lg'
          tooltip='NEO'
          render={<Link href='/dashboard/overview' aria-label='NEO — Início' />}
        >
          <span
            aria-hidden='true'
            className='bg-primary text-primary-foreground grid size-8 flex-none place-items-center rounded-lg font-bold'
          >
            N
          </span>
          <span className='font-bold tracking-widest'>NEO</span>
        </SidebarMenuButton>
      </SidebarMenuItem>
    </SidebarMenu>
  );
}

export default function AppSidebar({
  espacoAtivo: _espacoAtivo
}: { espacoAtivo?: EspacoDTO } = {}) {
  const pathname = usePathname() ?? '';
  const { isMobile, setOpenMobile } = useSidebar();

  return (
    <Sidebar collapsible='icon' variant='inset'>
      <SidebarHeader className={railPadding}>
        <MarcaNeo />
      </SidebarHeader>
      <SidebarContent className='overflow-x-hidden'>
        <SidebarGroup className={railPadding}>
          <SidebarMenu className='gap-0.5' aria-label='Menu principal'>
            {navItems.map((item) => {
              const Icon = item.icon ? Icons[item.icon] : Icons.logo;
              const active = isActivePath(pathname, item.url);
              return (
                <SidebarMenuItem key={item.title}>
                  <SidebarMenuButton
                    tooltip={item.title}
                    isActive={active}
                    className={itemClass}
                    render={
                      <Link
                        href={item.url}
                        aria-label={item.title}
                        aria-current={active ? 'page' : undefined}
                      />
                    }
                    onClick={() => {
                      if (isMobile) setOpenMobile(false);
                    }}
                  >
                    <Icon />
                    <span>{item.title}</span>
                  </SidebarMenuButton>
                </SidebarMenuItem>
              );
            })}
          </SidebarMenu>
        </SidebarGroup>
        <GrupoEspacos
          pathname={pathname}
          aoNavegar={() => {
            if (isMobile) setOpenMobile(false);
          }}
        />
      </SidebarContent>
      <SidebarFooter className={railPadding}>
        <UserMenu variante='sidebar' />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}

/** 0040 AC-15: um atalho por Espaço (ordem de criação) e o item "Novo Espaço". */
function GrupoEspacos({ pathname, aoNavegar }: { pathname: string; aoNavegar: () => void }) {
  const espacos = useUsuarioNeo()?.usuario.espacos ?? [];
  const criarEspaco = useCriarEspaco();

  return (
    <SidebarGroup className={railPadding}>
      <SidebarGroupLabel className='group-data-[collapsible=icon]:pointer-events-none'>
        Espaços
      </SidebarGroupLabel>
      <SidebarMenu className='gap-0.5' aria-label='Espaços'>
        {ordenarEspacos(espacos).map((espaco) => {
          const url = rotaDoEspaco(espaco.id);
          const active = isActivePath(pathname, url);
          return (
            <SidebarMenuItem key={espaco.id} data-tipo={espaco.tipo}>
              <SidebarMenuButton
                tooltip={espaco.nome}
                isActive={active}
                className={itemClass}
                render={
                  <Link
                    href={url}
                    aria-label={espaco.nome}
                    title={espaco.nome}
                    aria-current={active ? 'page' : undefined}
                  />
                }
                onClick={aoNavegar}
              >
                <IconeDoTipoEspaco tipo={espaco.tipo} size={16} />
                <span className='truncate'>{espaco.nome}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          );
        })}
        {criarEspaco ? (
          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip='Novo Espaço'
              className={itemClass}
              onClick={() => {
                aoNavegar();
                criarEspaco.abrir();
              }}
            >
              <Icons.add />
              <span>Novo Espaço</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        ) : null}
      </SidebarMenu>
    </SidebarGroup>
  );
}
