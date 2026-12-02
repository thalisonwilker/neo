import { SignUp as ClerkSignUpForm } from '@clerk/nextjs';
import { Suspense } from 'react';
import { AuthShell } from './auth-shell';

/** `redirectUrl` já vem validado por `getPostLoginRedirect` (AC-3 e AC-4). */
export default function SignUpViewPage({ redirectUrl }: { redirectUrl: string }) {
  return (
    <AuthShell>
      <Suspense
        fallback={
          <p role='status' className='text-sm text-muted-foreground'>
            Carregando cadastro…
          </p>
        }
      >
        <ClerkSignUpForm forceRedirectUrl={redirectUrl} />
      </Suspense>
    </AuthShell>
  );
}
