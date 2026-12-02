import { auth } from '@clerk/nextjs/server';
import { EpicosView } from '@/features/epicos/components/epicos-view';

/** 0048: Gestão de Épicos do Espaço Trabalho. */
export default async function EspacoEpicosPage({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;

  return <EpicosView espacoId={id} />;
}
