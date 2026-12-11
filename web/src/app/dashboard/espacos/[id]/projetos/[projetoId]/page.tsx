import { exigirSessao } from '@/features/auth/server-session';
import { ProjetoVisaoGeralView } from '@/features/projetos/components/projeto-visao-geral';

/** 0044 AC-7: visão geral inicial pós-criação de um Projeto. */
export default async function ProjetoVisaoGeralPage({
  params
}: {
  params: Promise<{ id: string; projetoId: string }>;
}) {
  await exigirSessao();
  const { id, projetoId } = await params;
  return <ProjetoVisaoGeralView espacoId={id} projetoId={projetoId} />;
}
