'use client';

import { useAuth } from '@clerk/nextjs';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';

import { resolveRootDestination } from '@/features/auth/access';

export default function Page() {
  const { isLoaded, userId } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isLoaded) {
      router.replace(resolveRootDestination(Boolean(userId)));
    }
  }, [isLoaded, router, userId]);

  return (
    <main className='flex min-h-screen items-center justify-center text-sm text-muted-foreground'>
      Carregando NEO…
    </main>
  );
}
