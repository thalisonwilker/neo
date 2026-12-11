import { render } from '@testing-library/react';
import type { ReactNode } from 'react';
import { describe, expect, it, vi } from 'vitest';

const captured = vi.hoisted(() => ({ redirectUrl: undefined as string | undefined }));

vi.mock('@/features/auth/components/sign-in-view', () => ({
  default: (props: { redirectUrl: string }) => {
    captured.redirectUrl = props.redirectUrl;
    return null;
  }
}));
vi.mock('next/headers', () => ({
  headers: async () => new Headers({ host: 'localhost:3100' })
}));

import SignInPage from './sign-in/page';

type Params = Promise<{ redirect_url?: string | string[] }>;
const params = (redirect_url?: string | string[]): Params => Promise.resolve({ redirect_url });

async function destinationOf(redirectUrl?: string | string[]) {
  const ui = (await SignInPage({ searchParams: params(redirectUrl) })) as ReactNode;
  render(ui);
  return captured.redirectUrl;
}

describe('AC-3 e AC-4: destino pós-login na tela de entrada', () => {
  it('AC-3: leva ao caminho interno pedido', async () => {
    expect(await destinationOf('/dashboard/kanban')).toBe('/dashboard/kanban');
  });

  it('AC-3: reduz a URL absoluta da mesma origem a caminho e consulta', async () => {
    expect(await destinationOf('http://localhost:3100/dashboard/kanban?x=1')).toBe(
      '/dashboard/kanban?x=1'
    );
  });

  it('AC-3: sem redirect_url, leva a /dashboard/overview', async () => {
    expect(await destinationOf()).toBe('/dashboard/overview');
  });

  it('AC-3: com redirect_url repetido, usa o primeiro', async () => {
    expect(await destinationOf(['/dashboard/chat', '/dashboard/kanban'])).toBe('/dashboard/chat');
  });

  it.each([
    'https://evil.example',
    '//evil.example',
    'javascript:alert(1)',
    'http://localhost:3100.evil.example/x',
    '/auth/sign-in'
  ])('AC-4: ignora %s e usa /dashboard/overview', async (raw) => {
    expect(await destinationOf(raw)).toBe('/dashboard/overview');
  });
});
