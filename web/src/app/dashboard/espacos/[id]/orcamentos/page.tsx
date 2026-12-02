import { auth } from '@clerk/nextjs/server';
import { OrcamentoDashboardView } from '@/features/orcamentos/components/orcamento-dashboard-view';

/** 0050: Dashboard de Orçamentos do Espaço Trabalho. */
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;
  return <OrcamentoDashboardView espacoId={id} />;
}
