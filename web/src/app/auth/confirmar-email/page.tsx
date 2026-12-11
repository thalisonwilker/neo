import ConfirmarEmailView from '@/features/auth/components/confirmar-email-view';
import { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Confirmar e-mail | NEO',
  description: 'Confirme o e-mail da sua conta no painel do NEO.'
};

export default function Page() {
  return <ConfirmarEmailView />;
}
