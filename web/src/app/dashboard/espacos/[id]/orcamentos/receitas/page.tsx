import { exigirSessao } from '@/features/auth/server-session';
import { LancamentosView } from '@/features/orcamentos/components/lancamentos-view';

/** 0050: Receitas do Espaço Trabalho. */
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  await exigirSessao();
  const { id } = await params;
  return <LancamentosView espacoId={id} tipo='receita' />;
}
