/**
 * 0052 AC-14: o navegador só fala com o painel; este route handler repassa os pedidos à API.
 * O endereço da API é lido em tempo de execução, então a mesma imagem serve a qualquer ambiente.
 */
const API_PADRAO = 'http://localhost:8001';
const CABECALHOS_DE_IDA = ['content-type', 'cookie', 'origin', 'idempotency-key', 'x-request-id'];
const CABECALHOS_DE_VOLTA = ['content-type', 'x-request-id'];

type Contexto = { params: Promise<{ path: string[] }> };

export const dynamic = 'force-dynamic';

async function repassar(req: Request, { params }: Contexto): Promise<Response> {
  const { path } = await params;
  const permitido = path[0] === 'v1' || (path.length === 1 && path[0] === 'health');
  if (!permitido || path.some((parte) => parte === '.' || parte === '..')) {
    return new Response(null, { status: 404 });
  }

  const base = (process.env.NEO_API_INTERNAL_URL?.trim() || API_PADRAO).replace(/\/+$/, '');
  const destino = `${base}/${path.map(encodeURIComponent).join('/')}${new URL(req.url).search}`;
  const headers = new Headers();
  for (const nome of CABECALHOS_DE_IDA) {
    const valor = req.headers.get(nome);
    if (valor !== null) headers.set(nome, valor);
  }

  let resposta: Response;
  try {
    resposta = await fetch(destino, {
      method: req.method,
      headers,
      body: req.method === 'GET' || req.method === 'HEAD' ? undefined : await req.arrayBuffer(),
      redirect: 'manual',
      cache: 'no-store'
    });
  } catch {
    return Response.json(
      { erro: 'api_indisponivel', mensagem: 'Não foi possível falar com o Neo agora' },
      { status: 503 }
    );
  }

  const saida = new Headers({ 'cache-control': 'no-store' });
  for (const nome of CABECALHOS_DE_VOLTA) {
    const valor = resposta.headers.get(nome);
    if (valor !== null) saida.set(nome, valor);
  }
  for (const cookie of resposta.headers.getSetCookie()) saida.append('set-cookie', cookie);

  const semCorpo = resposta.status === 204 || resposta.status === 304;
  return new Response(semCorpo ? null : await resposta.arrayBuffer(), {
    status: resposta.status,
    headers: saida
  });
}

export {
  repassar as DELETE,
  repassar as GET,
  repassar as PATCH,
  repassar as POST,
  repassar as PUT
};
