import { auth } from '@clerk/nextjs/server';
import { SaldoView } from '@/features/orcamentos/components/saldo-view';

/** 0050: Saldo por projeto e teto planejado. */
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;
  return <SaldoView espacoId={id} />;
}
