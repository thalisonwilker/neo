import { auth } from '@clerk/nextjs/server';
import { ReunioesView } from '@/features/reunioes/components/reunioes-view';

/** 0048: Central de Reuniões e Agenda do Espaço Trabalho. */
export default async function EspacoReunioesPage({ params }: { params: Promise<{ id: string }> }) {
  await auth.protect();
  const { id } = await params;

  return <ReunioesView espacoId={id} />;
}
