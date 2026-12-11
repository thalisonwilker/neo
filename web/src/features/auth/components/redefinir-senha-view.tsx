'use client';

import Link from 'next/link';
import { useState } from 'react';

import { SIGN_IN_PATH } from '../access';
import { redefinirSenha } from '../api';
import { useTokenDoLink } from '../use-token-do-link';
import { AuthShell } from './auth-shell';
import { Campo } from './campo';
import { Formulario, Titulo } from './formulario';

export default function RedefinirSenhaView() {
  const token = useTokenDoLink();
  const [pronto, setPronto] = useState(false);

  return (
    <AuthShell>
      {pronto ? (
        <Titulo titulo='Senha alterada' texto='Entre com a senha nova.' />
      ) : (
        <>
          <Titulo titulo='Nova senha' texto='A senha deve ter entre 10 e 128 caracteres.' />
          <Formulario
            rotuloDoBotao='Salvar senha'
            aoEnviar={(d) => redefinirSenha(token, String(d.get('senha')))}
            aoConcluir={() => setPronto(true)}
          >
            {(erros) => (
              <Campo
                rotulo='Senha nova'
                name='senha'
                type='password'
                autoComplete='new-password'
                minLength={10}
                maxLength={128}
                erro={erros.senha}
              />
            )}
          </Formulario>
        </>
      )}
      <Link href={SIGN_IN_PATH} className='text-muted-foreground text-sm hover:underline'>
        Ir para a entrada
      </Link>
    </AuthShell>
  );
}
