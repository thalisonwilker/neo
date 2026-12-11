// @vitest-environment node
import { NextRequest } from 'next/server';
import { describe, expect, it } from 'vitest';

import proxy, { config } from './proxy';

const origin = 'http://localhost:3100';
const get = (path: string, comSessao = false) =>
  new NextRequest(`${origin}${path}`, {
    headers: comSessao ? { cookie: 'neo_sessao=abc' } : {}
  });

describe('AC-2: acesso sem sessão leva à entrada com o destino', () => {
  it('AC-2: redireciona uma página protegida para /auth/sign-in com redirect_url', () => {
    const res = proxy(get('/dashboard/kanban'));
    expect(res.status).toBe(307);
    expect(res.headers.get('location')).toBe(
      `${origin}/auth/sign-in?redirect_url=%2Fdashboard%2Fkanban`
    );
  });

  it('AC-2: preserva a consulta do pedido no redirect_url', () => {
    expect(proxy(get('/dashboard/chat?tab=1')).headers.get('location')).toBe(
      `${origin}/auth/sign-in?redirect_url=%2Fdashboard%2Fchat%3Ftab%3D1`
    );
  });
});

describe('0052 AC-6: o proxy aplica a política de acesso', () => {
  it.each(['/dashboard/overview', '/dashboard', '/primeiro-acesso', '/boas-vindas'])(
    '0052 AC-6: com o cookie de Sessão, %s segue adiante',
    (path) => {
      expect(proxy(get(path, true)).headers.get('location')).toBeNull();
    }
  );

  it.each(['/auth/sign-in', '/auth/sign-up', '/auth/redefinir-senha', '/', '/api/neo/v1/me'])(
    '0052 AC-6: sem Sessão, %s segue adiante',
    (path) => {
      expect(proxy(get(path)).headers.get('location')).toBeNull();
    }
  );

  it('0052 AC-14: o proxy não intercepta o repasse à API', () => {
    expect(config.matcher.some((rota) => rota.startsWith('/api'))).toBe(false);
  });
});
