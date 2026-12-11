// @vitest-environment node
import { afterEach, describe, expect, it, vi } from 'vitest';

import { GET, POST } from './[...path]/route';

const fetchMock = vi.fn();
const contexto = (...path: string[]) => ({ params: Promise.resolve({ path }) });

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe('0052 AC-14: o painel repassa os pedidos à API', () => {
  it('0052 AC-14: usa o endereço de execução e leva cookie, Origin e Set-Cookie', async () => {
    vi.stubEnv('NEO_API_INTERNAL_URL', 'http://api:8000/');
    vi.stubGlobal('fetch', fetchMock);
    fetchMock.mockResolvedValue(
      new Response(null, { status: 204, headers: { 'set-cookie': 'neo_sessao=t; HttpOnly' } })
    );

    const res = await POST(
      new Request('http://painel.local/api/neo/v1/auth/entrar?x=1', {
        method: 'POST',
        body: '{}',
        headers: {
          cookie: 'neo_sessao=a',
          origin: 'http://painel.local',
          'x-forwarded-for': '1.2.3.4'
        }
      }),
      contexto('v1', 'auth', 'entrar')
    );

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('http://api:8000/v1/auth/entrar?x=1');
    expect(init.headers.get('cookie')).toBe('neo_sessao=a');
    expect(init.headers.get('origin')).toBe('http://painel.local');
    expect(init.headers.get('x-forwarded-for')).toBeNull();
    expect(res.status).toBe(204);
    expect(res.headers.get('set-cookie')).toContain('neo_sessao=t');
  });

  it.each([['docs'], ['v1', '..', 'docs']])(
    '0052 AC-14: não repassa caminhos fora da API (%s)',
    async (...path) => {
      vi.stubGlobal('fetch', fetchMock.mockClear());
      const res = await GET(new Request('http://painel.local/api/neo'), contexto(...path));
      expect(res.status).toBe(404);
      expect(fetchMock).not.toHaveBeenCalled();
    }
  );

  it('0052 AC-14: API fora do ar vira 503 em português', async () => {
    vi.stubGlobal('fetch', fetchMock.mockRejectedValue(new Error('ECONNREFUSED')));
    const res = await GET(new Request('http://painel.local/api/neo/v1/me'), contexto('v1', 'me'));
    expect(res.status).toBe(503);
    expect((await res.json()).erro).toBe('api_indisponivel');
  });
});
