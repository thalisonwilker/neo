import { auth } from '@clerk/nextjs/server';
import { ConfiguracaoModuloProjetosWrapper } from '@/features/projetos/components/configuracao/configuracao-projetos-view';

/** 0046 AC-1: página dedicada de configurações do módulo Projetos no Espaço Trabalho. */
export default async function ConfiguracoesProjetosPage({
  params
}: {
  params: Promise<{ id: string }>;
}) {
  await auth.protect();
  const { id } = await params;
  return <ConfiguracaoModuloProjetosWrapper espacoId={id} />;
}
