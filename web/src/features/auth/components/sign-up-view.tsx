'use client';

import Link from 'next/link';
import { useState } from 'react';

import { SIGN_IN_PATH } from '../access';
import { cadastrar } from '../api';
import { AuthShell } from './auth-shell';
import { Campo } from './campo';
import { Formulario, Titulo } from './formulario';

export default function SignUpViewPage() {
  const [enviado, setEnviado] = useState(false);

  return (
    <AuthShell>
      {enviado ? (
        <Titulo
          titulo='Verifique seu e-mail'
          texto='Enviamos os próximos passos. Confirme o e-mail para poder entrar.'
        />
      ) : (
        <>
          <Titulo titulo='Criar conta' texto='A senha deve ter entre 10 e 128 caracteres.' />
          <Formulario
            rotuloDoBotao='Criar conta'
            aoEnviar={(d) => cadastrar(String(d.get('email')), String(d.get('senha')))}
            aoConcluir={() => setEnviado(true)}
          >
            {(erros) => (
              <>
                <Campo
                  rotulo='E-mail'
                  name='email'
                  type='email'
                  autoComplete='email'
                  erro={erros.email}
                />
                <Campo
                  rotulo='Senha'
                  name='senha'
                  type='password'
                  autoComplete='new-password'
                  minLength={10}
                  maxLength={128}
                  erro={erros.senha}
                />
              </>
            )}
          </Formulario>
        </>
      )}
      <Link href={SIGN_IN_PATH} className='text-muted-foreground text-sm hover:underline'>
        Já tenho conta
      </Link>
    </AuthShell>
  );
}
