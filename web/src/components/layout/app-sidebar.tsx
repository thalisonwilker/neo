'use client';
import { Badge } from '@/components/ui/badge';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
  SidebarRail,
  SidebarSeparator,
  useSidebar
} from '@/components/ui/sidebar';
import { IconeDoTipoEspaco } from '@/features/espacos/components/icone-do-tipo';
import { navegacaoDoEspaco, type EntradaNavegacaoEspaco } from '@/features/espacos/navegacao';
import { PERFIS_DE_TIPO } from '@/features/espacos/perfis';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import type { EspacoDTO } from '@/lib/api';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icons } from '../icons';
import { resolverModoDoShell } from './shell-mode';
import { UserMenu } from './user-menu';

const itemClass =
  'text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground data-active:bg-sidebar-accent data-active:font-medium data-active:text-sidebar-accent-foreground data-active:hover:bg-sidebar-accent [&>svg]:text-sidebar-foreground/60 data-active:[&>svg:first-child]:text-sidebar-primary';
// 4px horizontal padding on the icon rail lets 32px buttons fit the 2.375rem rail
const railPadding = 'group-data-[collapsible=icon]:px-1';

/** Selo visual padrão para funcionalidades ainda não implementadas (0042 AC-4). */
function SeloEmBreve({ className }: { className?: string }) {
  return (
    <Badge
      variant='outline'
      className={`border-border/70 text-muted-foreground ml-auto h-4 shrink-0 px-1.5 text-[10px] font-normal ${className ?? ''}`}
    >
      Em breve
    </Badge>
  );
}

/** 0042 AC-2, AC-3, AC-4: renderiza um grupo expansível ou item direto do catálogo do Espaço. */
function EntradaDeNavegacaoDoEspaco({
  entrada,
  espacoId,
  pathname,
  aoNavegar
}: {
  entrada: EntradaNavegacaoEspaco;
  espacoId: string;
  pathname: string;
  aoNavegar: () => void;
}) {
  const IconePrincipal = Icons[entrada.icone];

  if (entrada.kind === 'grupo') {
    return (
      <SidebarMenuItem key={`${espacoId}-${entrada.id}`} data-grupo={entrada.id}>
        <Collapsible defaultOpen={entrada.expandidoPorPadrao} className='group/collapsible'>
          <SidebarMenuButton
            tooltip={entrada.titulo}
            className={itemClass}
            render={<CollapsibleTrigger />}
          >
            <IconePrincipal aria-hidden />
            <span className='truncate'>{entrada.titulo}</span>
            <Icons.chevronRight
              className='ml-auto size-4 transition-transform duration-200 group-data-open/collapsible:rotate-90 group-data-[collapsible=icon]:hidden'
              aria-hidden
            />
          </SidebarMenuButton>
          <CollapsibleContent>
            <SidebarMenuSub aria-label={entrada.titulo}>
              {entrada.itens.map((subitem) => {
                const IconeSub = Icons[subitem.icone];
                if (subitem.href && !subitem.emBreve) {
                  const ativo = pathname === subitem.href;
                  return (
                    <SidebarMenuSubItem key={subitem.id}>
                      <SidebarMenuSubButton
                        isActive={ativo}
                        render={
                          <Link
                            href={subitem.href}
                            aria-label={subitem.titulo}
                            aria-current={ativo ? 'page' : undefined}
                          />
                        }
                        onClick={aoNavegar}
                      >
                        <IconeSub aria-hidden />
                        <span className='truncate'>{subitem.titulo}</span>
                      </SidebarMenuSubButton>
                    </SidebarMenuSubItem>
                  );
                }
                return (
                  <SidebarMenuSubItem key={subitem.id}>
                    <SidebarMenuSubButton
                      aria-disabled='true'
                      className='hover:text-sidebar-foreground cursor-not-allowed justify-between hover:bg-transparent'
                      render={
                        <button
                          type='button'
                          aria-disabled='true'
                          aria-label={`${subitem.titulo} (Em breve)`}
                          onClick={(e) => e.preventDefault()}
                        />
                      }
                    >
                      <span className='flex min-w-0 items-center gap-2'>
                        <IconeSub className='size-4 shrink-0' aria-hidden />
                        <span className='truncate'>{subitem.titulo}</span>
                      </span>
                      <SeloEmBreve className='ml-1' />
                    </SidebarMenuSubButton>
                  </SidebarMenuSubItem>
                );
              })}
            </SidebarMenuSub>
          </CollapsibleContent>
        </Collapsible>
      </SidebarMenuItem>
    );
  }

  if (entrada.href && !entrada.emBreve) {
    const ativo = pathname === entrada.href;
    return (
      <SidebarMenuItem data-grupo={entrada.id}>
        <SidebarMenuButton
          tooltip={entrada.titulo}
          isActive={ativo}
          className={itemClass}
          render={
            <Link
              href={entrada.href}
              aria-label={entrada.titulo}
              aria-current={ativo ? 'page' : undefined}
            />
          }
          onClick={aoNavegar}
        >
          <IconePrincipal aria-hidden />
          <span className='truncate'>{entrada.titulo}</span>
        </SidebarMenuButton>
      </SidebarMenuItem>
    );
  }

  return (
    <SidebarMenuItem data-grupo={entrada.id}>
      <SidebarMenuButton
        tooltip={`${entrada.titulo} (Em breve)`}
        className={`${itemClass} cursor-not-allowed opacity-70 hover:bg-transparent`}
        render={
          <button
            type='button'
            aria-disabled='true'
            aria-label={`${entrada.titulo} (Em breve)`}
            onClick={(e) => e.preventDefault()}
          />
        }
      >
        <IconePrincipal aria-hidden />
        <span className='truncate'>{entrada.titulo}</span>
        <SeloEmBreve className='group-data-[collapsible=icon]:hidden' />
      </SidebarMenuButton>
    </SidebarMenuItem>
  );
}

/**
 * 0041 AC-4, 0042 AC-2 e 0043 AC-1 a AC-4:
 * 1) Perfil no topo fixo, 2) Contexto do Espaço, 3) Navegação contextual rolável, 4) "Voltar ao Início" no rodapé fixo.
 */
export default function AppSidebar({ espacoAtivo }: { espacoAtivo?: EspacoDTO } = {}) {
  const pathname = usePathname() ?? '';
  const { isMobile, setOpenMobile } = useSidebar();
  const usuario = useUsuarioNeo()?.usuario;
  const espacoAtual = espacoAtivo ?? resolverModoDoShell({ pathname, usuario }).espacoAtivo;

  const fecharMobile = () => {
    if (isMobile) setOpenMobile(false);
  };

  const entradas = espacoAtual ? navegacaoDoEspaco(espacoAtual.tipo, espacoAtual.id) : [];

  return (
    <Sidebar collapsible='icon' variant='inset'>
      <SidebarHeader className={railPadding}>
        <UserMenu variante='sidebar' aoNavegar={fecharMobile} />
      </SidebarHeader>
      <SidebarSeparator className='mx-0' />
      <SidebarContent className='overflow-x-hidden'>
        {espacoAtual ? (
          <SidebarGroup className={railPadding} aria-label='Espaço selecionado'>
            <div
              data-slot='espaco-contexto'
              data-tipo={espacoAtual.tipo}
              className='flex items-center gap-2 px-2 py-1.5 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0'
            >
              <IconeDoTipoEspaco tipo={espacoAtual.tipo} size={16} />
              <div className='flex min-w-0 flex-col group-data-[collapsible=icon]:hidden'>
                <span
                  className='truncate text-xs font-semibold tracking-wide'
                  style={{ color: PERFIS_DE_TIPO[espacoAtual.tipo].cor }}
                  title={espacoAtual.nome}
                >
                  {espacoAtual.nome}
                </span>
                <span className='text-muted-foreground truncate text-[11px]'>
                  {PERFIS_DE_TIPO[espacoAtual.tipo].rotulo}
                </span>
              </div>
            </div>
            <SidebarMenu className='gap-0.5' aria-label='Navegação do Espaço'>
              {entradas.map((entrada) => (
                <EntradaDeNavegacaoDoEspaco
                  key={`${espacoAtual.id}-${entrada.id}`}
                  entrada={entrada}
                  espacoId={espacoAtual.id}
                  pathname={pathname}
                  aoNavegar={fecharMobile}
                />
              ))}
            </SidebarMenu>
          </SidebarGroup>
        ) : null}
      </SidebarContent>
      <SidebarSeparator className='mx-0' />
      <SidebarFooter className={railPadding}>
        <SidebarMenu className='gap-0.5' aria-label='Navegação global'>
          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip='Voltar ao Início'
              className={itemClass}
              render={<Link href='/dashboard/overview' aria-label='Voltar ao Início' />}
              onClick={fecharMobile}
            >
              <Icons.chevronLeft />
              <span>Voltar ao Início</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
