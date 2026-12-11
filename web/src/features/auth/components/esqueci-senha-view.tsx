'use client';

import Link from 'next/link';
import { useState } from 'react';

import { SIGN_IN_PATH } from '../access';
import { pedirNovaSenha } from '../api';
import { AuthShell } from './auth-shell';
import { Campo } from './campo';
import { Formulario, Titulo } from './formulario';

export default function EsqueciSenhaView() {
  const [enviado, setEnviado] = useState(false);

  return (
    <AuthShell>
      {enviado ? (
        <Titulo
          titulo='Verifique seu e-mail'
          texto='Se houver uma conta, enviamos um link válido por 1 hora.'
        />
      ) : (
        <>
          <Titulo titulo='Esqueci a senha' texto='Informe o e-mail da sua conta.' />
          <Formulario
            rotuloDoBotao='Enviar link'
            aoEnviar={(d) => pedirNovaSenha(String(d.get('email')))}
            aoConcluir={() => setEnviado(true)}
          >
            {(erros) => (
              <Campo
                rotulo='E-mail'
                name='email'
                type='email'
                autoComplete='email'
                erro={erros.email}
              />
            )}
          </Formulario>
        </>
      )}
      <Link href={SIGN_IN_PATH} className='text-muted-foreground text-sm hover:underline'>
        Voltar para a entrada
      </Link>
    </AuthShell>
  );
}
