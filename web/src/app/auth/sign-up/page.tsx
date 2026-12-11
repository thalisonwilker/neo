import SignUpViewPage from '@/features/auth/components/sign-up-view';
import { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Cadastrar | NEO',
  description: 'Crie sua conta no painel do NEO.'
};

export default function Page() {
  return <SignUpViewPage />;
}
