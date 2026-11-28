import { auth } from '@clerk/nextjs/server';
import { ProjetoVisaoGeralView } from '@/features/projetos/components/projeto-visao-geral';

/** 0044 AC-7: visão geral inicial pós-criação de um Projeto. */
export default async function ProjetoVisaoGeralPage({
  params
}: {
  params: Promise<{ id: string; projetoId: string }>;
}) {
  await auth.protect();
  const { id, projetoId } = await params;
  return <ProjetoVisaoGeralView espacoId={id} projetoId={projetoId} />;
}
