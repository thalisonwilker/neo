import EsqueciSenhaView from '@/features/auth/components/esqueci-senha-view';
import { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Esqueci a senha | NEO',
  description: 'Recupere o acesso ao painel do NEO.'
};

export default function Page() {
  return <EsqueciSenhaView />;
}
