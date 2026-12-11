import { exigirSessao } from '@/features/auth/server-session';
import { ConfiguracaoModuloProjetosWrapper } from '@/features/projetos/components/configuracao/configuracao-projetos-view';

/** 0046 AC-1: página dedicada de configurações do módulo Projetos no Espaço Trabalho. */
export default async function ConfiguracoesProjetosPage({
  params
}: {
  params: Promise<{ id: string }>;
}) {
  await exigirSessao();
  const { id } = await params;
  return <ConfiguracaoModuloProjetosWrapper espacoId={id} />;
}
