import { exigirSessao } from '@/features/auth/server-session';
import { ReunioesView } from '@/features/reunioes/components/reunioes-view';

/** 0048: Central de Reuniões e Agenda do Espaço Trabalho. */
export default async function EspacoReunioesPage({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;

  return <ReunioesView espacoId={id} />;
}
