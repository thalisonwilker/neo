// @vitest-environment node
import { describe, expect, it, vi } from 'vitest';

const mocks = vi.hoisted(() => ({
  temSessao: vi.fn(),
  // Como o Next, `redirect` interrompe a execução lançando uma exceção.
  redirect: vi.fn((url: string) => {
    throw new Error(`NEXT_REDIRECT:${url}`);
  })
}));

vi.mock('@/features/auth/server-session', () => ({ temSessao: mocks.temSessao }));
vi.mock('next/navigation', () => ({ redirect: mocks.redirect }));

import Dashboard from './dashboard/page';
import Page from './page';

describe.each([
  ['/', Page],
  ['/dashboard', Dashboard]
])('AC-5: %s decide pela sessão', (_rota, pagina) => {
  it('AC-5: com sessão, vai a /dashboard/overview', async () => {
    mocks.temSessao.mockResolvedValue(true);
    await expect(pagina()).rejects.toThrow('NEXT_REDIRECT:/dashboard/overview');
  });

  it('AC-5: sem sessão, vai a /auth/sign-in', async () => {
    mocks.temSessao.mockResolvedValue(false);
    await expect(pagina()).rejects.toThrow('NEXT_REDIRECT:/auth/sign-in');
  });
});
