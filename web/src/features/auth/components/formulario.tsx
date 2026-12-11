'use client';

import { Button } from '@/components/ui/button';
import { useState, type FormEvent, type ReactNode } from 'react';

import type { ResultadoConta } from '../api';

/** Estado de envio, erro por campo e erro geral, comum às telas de conta. */
export function Formulario({
  rotuloDoBotao,
  aoEnviar,
  aoConcluir,
  children
}: {
  rotuloDoBotao: string;
  aoEnviar: (dados: FormData) => Promise<ResultadoConta>;
  aoConcluir: (form: HTMLFormElement) => void;
  children: (erros: Record<string, string>) => ReactNode;
}) {
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<{ campo?: string; mensagem: string } | null>(null);

  async function submeter(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const form = evento.currentTarget;
    setEnviando(true);
    setErro(null);
    const resultado = await aoEnviar(new FormData(form));
    setEnviando(false);
    if (resultado.ok) aoConcluir(form);
    else setErro(resultado.erro);
  }

  return (
    <form onSubmit={submeter} className='grid w-full gap-4'>
      {children(erro?.campo ? { [erro.campo]: erro.mensagem } : {})}
      {erro && !erro.campo ? (
        <p role='alert' className='text-destructive text-sm'>
          {erro.mensagem}
        </p>
      ) : null}
      <Button type='submit' disabled={enviando}>
        {enviando ? 'Enviando…' : rotuloDoBotao}
      </Button>
    </form>
  );
}

export function Titulo({ titulo, texto }: { titulo: string; texto: string }) {
  return (
    <div className='grid gap-1 text-center'>
      <h1 className='text-2xl font-bold'>{titulo}</h1>
      <p className='text-muted-foreground text-sm'>{texto}</p>
    </div>
  );
}
