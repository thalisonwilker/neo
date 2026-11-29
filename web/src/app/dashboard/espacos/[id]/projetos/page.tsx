import { auth } from '@clerk/nextjs/server';
import { TodosOsProjetosView } from '@/features/projetos/components/projeto-lista-view';

/** 0045 AC-1: página dedicada de listagem de Projetos ("Todos os Projetos") no Espaço Trabalho. */
export default async function ProjetosEspacoPage({
  params
}: {
  params: Promise<{ id: string }>;
}) {
  await auth.protect();
  const { id } = await params;
  return <TodosOsProjetosView espacoId={id} />;
}
