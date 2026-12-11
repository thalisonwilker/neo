'use client';

import Link from 'next/link';
import { useState } from 'react';

import { SIGN_IN_PATH } from '../access';
import { confirmarEmail } from '../api';
import { useTokenDoLink } from '../use-token-do-link';
import { AuthShell } from './auth-shell';
import { Campo } from './campo';
import { Formulario, Titulo } from './formulario';

export default function ConfirmarEmailView() {
  const token = useTokenDoLink();
  const [confirmado, setConfirmado] = useState(false);

  return (
    <AuthShell>
      {confirmado ? (
        <Titulo titulo='E-mail confirmado' texto='Agora você já pode entrar.' />
      ) : (
        <>
          <Titulo
            titulo='Confirmar e-mail'
            texto='Digite a senha que você escolheu ao criar a conta.'
          />
          <Formulario
            rotuloDoBotao='Confirmar meu e-mail'
            aoEnviar={(d) => confirmarEmail(token, String(d.get('senha')))}
            aoConcluir={() => setConfirmado(true)}
          >
            {(erros) => (
              <Campo
                rotulo='Senha'
                name='senha'
                type='password'
                autoComplete='current-password'
                erro={erros.senha}
              />
            )}
          </Formulario>
          <p className='text-muted-foreground text-center text-sm'>
            Se o link expirou, entre para receber outro. Não criou a conta ou não lembra a senha?{' '}
            <Link href='/auth/esqueci-senha' className='underline'>
              Crie uma senha nova
            </Link>
            .
          </p>
        </>
      )}
      <Link href={SIGN_IN_PATH} className='text-muted-foreground text-sm hover:underline'>
        Ir para a entrada
      </Link>
    </AuthShell>
  );
}
