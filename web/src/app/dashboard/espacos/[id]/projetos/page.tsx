import { exigirSessao } from '@/features/auth/server-session';
import { TodosOsProjetosView } from '@/features/projetos/components/projeto-lista-view';

/** 0045 AC-1: página dedicada de listagem de Projetos ("Todos os Projetos") no Espaço Trabalho. */
export default async function ProjetosEspacoPage({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;
  return <TodosOsProjetosView espacoId={id} />;
}
