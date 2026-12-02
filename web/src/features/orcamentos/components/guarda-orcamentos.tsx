'use client';

import type { ReactNode } from 'react';
import Link from 'next/link';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { PERFIS_DE_TIPO, rotaDoEspaco } from '@/features/espacos/perfis';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import type { EspacoDTO } from '@/lib/api';

interface GuardaOrcamentosProps {
  espacoId: string;
  titulo: string;
  children: (espaco: EspacoDTO) => ReactNode;
}

/** 0050: orçamentos só existem em Espaços do tipo Trabalho pertencentes ao usuário. */
export function GuardaOrcamentos({ espacoId, titulo, children }: GuardaOrcamentosProps) {
  const contexto = useUsuarioNeo();
  const espaco = contexto?.usuario.espacos.find((e) => e.id === espacoId) ?? null;

  if (!espaco) {
    return (
      <>
        <title>Espaço não encontrado | NEO</title>
        <EspacoNaoEncontrado />
      </>
    );
  }

  if (espaco.tipo !== 'trabalho') {
    return (
      <>
        <title>Acesso indisponível | NEO</title>
        <div className='mx-auto flex max-w-xl flex-1 flex-col justify-center p-6'>
          <Card>
            <CardHeader>
              <CardTitle>Orçamentos disponíveis apenas em Espaços de Trabalho</CardTitle>
              <CardDescription>
                O Espaço <strong>{espaco.nome}</strong> é do tipo{' '}
                {PERFIS_DE_TIPO[espaco.tipo].rotulo}.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Link
                href={rotaDoEspaco(espaco.id)}
                className='text-primary text-sm underline underline-offset-4'
              >
                Voltar ao Espaço
              </Link>
            </CardContent>
          </Card>
        </div>
      </>
    );
  }

  return (
    <>
      <title>
        {titulo} | {espaco.nome} | NEO
      </title>
      <div className='mx-auto flex w-full max-w-5xl flex-col gap-6 p-4 md:p-6'>
        {children(espaco)}
      </div>
    </>
  );
}
