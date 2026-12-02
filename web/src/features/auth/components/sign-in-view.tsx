import { SignIn as ClerkSignInForm } from '@clerk/nextjs';
import { Suspense } from 'react';
import { AuthShell } from './auth-shell';

/** `redirectUrl` já vem validado por `getPostLoginRedirect` (AC-3 e AC-4). */
export default function SignInViewPage({ redirectUrl }: { redirectUrl: string }) {
  return (
    <AuthShell>
      <Suspense
        fallback={
          <p role='status' className='text-sm text-muted-foreground'>
            Carregando entrada…
          </p>
        }
      >
        <ClerkSignInForm forceRedirectUrl={redirectUrl} />
      </Suspense>
    </AuthShell>
  );
}
