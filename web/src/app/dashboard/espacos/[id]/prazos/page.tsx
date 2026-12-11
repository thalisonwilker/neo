import { exigirSessao } from '@/features/auth/server-session';
import { PrazosView } from '@/features/prazos/components/prazos-view';

/** 0048: Central de Prazos do Espaço Trabalho. */
export default async function EspacoPrazosPage({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;

  return <PrazosView espacoId={id} />;
}
