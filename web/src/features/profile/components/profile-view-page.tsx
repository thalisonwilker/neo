'use client';

import { useState } from 'react';

import { trocarSenha } from '@/features/auth/api';
import { Campo } from '@/features/auth/components/campo';
import { Formulario } from '@/features/auth/components/formulario';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';

/** 0052 AC-12: e-mail da conta e troca de senha. */
export default function ProfileViewPage() {
  const contexto = useUsuarioNeo();
  const [trocada, setTrocada] = useState(false);

  return (
    <div className='flex w-full max-w-md flex-col gap-6 p-4'>
      <div className='grid gap-1'>
        <h1 className='text-2xl font-bold'>Minha conta</h1>
        <p className='text-muted-foreground text-sm'>{contexto?.usuario.email}</p>
      </div>
      <section className='grid gap-4' aria-label='Trocar senha'>
        <h2 className='text-lg font-semibold'>Trocar senha</h2>
        <Formulario
          rotuloDoBotao='Trocar senha'
          aoEnviar={(d) => {
            setTrocada(false);
            return trocarSenha(String(d.get('senha_atual')), String(d.get('senha_nova')));
          }}
          aoConcluir={(form) => {
            form.reset();
            setTrocada(true);
          }}
        >
          {(erros) => (
            <>
              <Campo
                rotulo='Senha atual'
                name='senha_atual'
                type='password'
                autoComplete='current-password'
                erro={erros.senha_atual}
              />
              <Campo
                rotulo='Senha nova'
                name='senha_nova'
                type='password'
                autoComplete='new-password'
                minLength={10}
                maxLength={128}
                erro={erros.senha}
              />
            </>
          )}
        </Formulario>
        {trocada ? (
          <p role='status' className='text-sm'>
            Senha alterada. As outras sessões foram encerradas.
          </p>
        ) : null}
      </section>
    </div>
  );
}
