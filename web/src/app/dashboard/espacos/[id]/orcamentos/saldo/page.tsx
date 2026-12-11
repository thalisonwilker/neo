import { exigirSessao } from '@/features/auth/server-session';
import { SaldoView } from '@/features/orcamentos/components/saldo-view';

/** 0050: Saldo por projeto e teto planejado. */
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;
  return <SaldoView espacoId={id} />;
}
