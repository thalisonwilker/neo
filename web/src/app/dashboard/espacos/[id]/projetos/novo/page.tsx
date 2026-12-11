import { exigirSessao } from '@/features/auth/server-session';
import { CriarProjetoView } from '@/features/projetos/components/criar-projeto-wizard';

/** 0044 AC-1: página dedicada de cadastro de Projeto em 4 etapas no Espaço Trabalho. */
export default async function NovoProjetoPage({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;
  return <CriarProjetoView espacoId={id} />;
}
