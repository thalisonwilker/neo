'use client';

import Link from 'next/link';

import { SIGN_UP_PATH } from '../access';
import { entrar } from '../api';
import { AuthShell } from './auth-shell';
import { Campo } from './campo';
import { Formulario, Titulo } from './formulario';

/** `redirectUrl` já vem validado por `getPostLoginRedirect`. */
export default function SignInViewPage({ redirectUrl }: { redirectUrl: string }) {
  return (
    <AuthShell>
      <Titulo titulo='Entrar' texto='Use o seu e-mail e a sua senha.' />
      <Formulario
        rotuloDoBotao='Entrar'
        aoEnviar={(d) => entrar(String(d.get('email')), String(d.get('senha')))}
        aoConcluir={() => window.location.assign(redirectUrl)}
      >
        {() => (
          <>
            <Campo rotulo='E-mail' name='email' type='email' autoComplete='email' />
            <Campo rotulo='Senha' name='senha' type='password' autoComplete='current-password' />
          </>
        )}
      </Formulario>
      <div className='text-muted-foreground flex w-full justify-between text-sm'>
        <Link href='/auth/esqueci-senha' className='hover:underline'>
          Esqueci a senha
        </Link>
        <Link href={SIGN_UP_PATH} className='hover:underline'>
          Criar conta
        </Link>
      </div>
    </AuthShell>
  );
}
