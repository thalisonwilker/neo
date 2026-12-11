import RedefinirSenhaView from '@/features/auth/components/redefinir-senha-view';
import { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Nova senha | NEO',
  description: 'Crie uma nova senha para o painel do NEO.'
};

export default function Page() {
  return <RedefinirSenhaView />;
}
