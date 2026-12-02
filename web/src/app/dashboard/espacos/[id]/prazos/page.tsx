import { auth } from '@clerk/nextjs/server';
import { PrazosView } from '@/features/prazos/components/prazos-view';

/** 0048: Central de Prazos do Espaço Trabalho. */
export default async function EspacoPrazosPage({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;

  return <PrazosView espacoId={id} />;
}
