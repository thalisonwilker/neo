import { resolveRootDestination } from '@/features/auth/access';
import { temSessao } from '@/features/auth/server-session';
import { redirect } from 'next/navigation';

export default async function Dashboard() {
  redirect(resolveRootDestination(await temSessao()));
}
