import { NextResponse, type NextRequest } from 'next/server';

import { buildSignInUrl, isProtectedPath } from '@/features/auth/access';
import { COOKIE_DE_SESSAO } from '@/features/auth/session';

/**
 * Primeira camada de proteção do painel: sem o cookie de Sessão, volta para a entrada.
 * Quem valida a Sessão é a API; `/api/neo` fica de fora porque a própria API responde 401.
 */
export default function proxy(req: NextRequest) {
  const { pathname, search } = req.nextUrl;
  if (!isProtectedPath(pathname) || req.cookies.has(COOKIE_DE_SESSAO)) return NextResponse.next();

  return NextResponse.redirect(new URL(buildSignInUrl(pathname, search), req.url));
}

export const config = {
  matcher: ['/dashboard/:path*', '/primeiro-acesso/:path*', '/boas-vindas/:path*']
};
