import { exigirSessao } from '@/features/auth/server-session';
import { TarefasView } from '@/features/tarefas/components/tarefas-view';

/** 0047: Gestão centralizada de Tarefas do Espaço Trabalho. */
export default async function EspacoTarefasPage({
  params,
  searchParams
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ projeto_id?: string }>;
}) {
  await exigirSessao();
  const { id } = await params;
  const { projeto_id } = await searchParams;

  return <TarefasView espacoId={id} projetoIdInicial={projeto_id} />;
}
