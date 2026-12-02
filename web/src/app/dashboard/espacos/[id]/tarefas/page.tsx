import { auth } from '@clerk/nextjs/server';
import { TarefasView } from '@/features/tarefas/components/tarefas-view';

/** 0047: Gestão centralizada de Tarefas do Espaço Trabalho. */
export default async function EspacoTarefasPage({
  params,
  searchParams
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ projeto_id?: string }>;
}) {
  await auth.protect();
  const { id } = await params;
  const { projeto_id } = await searchParams;

  return <TarefasView espacoId={id} projetoIdInicial={projeto_id} />;
}
