import { auth } from '@clerk/nextjs/server';
import { LancamentosView } from '@/features/orcamentos/components/lancamentos-view';

/** 0050: Despesas do Espaço Trabalho. */
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;
  return <LancamentosView espacoId={id} tipo='despesa' />;
}
