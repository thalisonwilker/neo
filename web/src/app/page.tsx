import { redirect } from 'next/navigation';

import { resolveRootDestination } from '@/features/auth/access';
import { temSessao } from '@/features/auth/server-session';

export default async function Page() {
  redirect(resolveRootDestination(await temSessao()));
}
