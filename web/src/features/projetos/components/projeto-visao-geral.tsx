'use client';

import { useAuth } from '@/features/auth/session';
import { IconAlertCircle, IconArrowLeft, IconCheck, IconMinus } from '@tabler/icons-react';
import Link from 'next/link';
import { useCallback, useEffect, useState } from 'react';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { useSignOut } from '@/features/auth/use-sign-out';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { IconeDoTipoEspaco } from '@/features/espacos/components/icone-do-tipo';
import { rotaDoEspaco } from '@/features/espacos/perfis';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import { fetchProjeto, type EspacoDTO, type ProjetoDTO } from '@/lib/api';
import {
  formatarDataProjeto,
  formatarHorasProjeto,
  RECURSOS_DE_PROJETO,
  ROTULO_CICLO_VIDA,
  ROTULO_METODOLOGIA_PROJETO,
  ROTULO_PRIORIDADE_PROJETO,
  ROTULO_STATUS_PROJETO,
  ROTULO_TIPO_PROJETO
} from '../projeto-rules';

const ABAS_FUTURAS_PROJETO = ['Épicos', 'Roadmap', 'Documentação', 'Configurações'] as const;

type EstadoCargaProjeto =
  | { estado: 'carregando' }
  | { estado: 'ok'; projeto: ProjetoDTO }
  | { estado: 'nao_encontrado' }
  | { estado: 'erro'; mensagem: string };

function ProjetoNaoEncontrado({ espaco }: { espaco: EspacoDTO }) {
  return (
    <div className='flex flex-1 flex-col items-center justify-center gap-3 p-6 text-center'>
      <h1 className='text-2xl font-semibold'>Projeto não encontrado</h1>
      <p className='text-muted-foreground text-sm'>
        Este Projeto não existe ou não pertence ao Espaço <strong>{espaco.nome}</strong>.
      </p>
      <Link
        href={rotaDoEspaco(espaco.id)}
        className='text-primary inline-flex items-center gap-1.5 text-sm underline underline-offset-4'
      >
        <IconArrowLeft className='size-4' aria-hidden />
        Voltar ao Espaço
      </Link>
    </div>
  );
}

function ConteudoProjeto({ espaco, projeto }: { espaco: EspacoDTO; projeto: ProjetoDTO }) {
  return (
    <div className='flex min-w-0 flex-1 flex-col gap-6 p-4 md:p-6'>
      <header className='flex flex-col gap-3 border-b pb-5 sm:flex-row sm:items-start sm:justify-between'>
        <div className='space-y-2'>
          <div className='flex flex-wrap items-center gap-2'>
            <Badge variant='outline' className='gap-1.5 border-[#00FFB2]/40 text-[#00FFB2]'>
              <IconeDoTipoEspaco tipo={espaco.tipo} size={14} />
              <span>{espaco.nome}</span>
            </Badge>
            <Badge variant='secondary'>{ROTULO_TIPO_PROJETO[projeto.tipo]}</Badge>
            <Badge>{ROTULO_STATUS_PROJETO[projeto.status]}</Badge>
            <Badge variant='outline'>
              Prioridade: {ROTULO_PRIORIDADE_PROJETO[projeto.prioridade]}
            </Badge>
            <Badge variant='outline'>{ROTULO_CICLO_VIDA[projeto.ciclo_vida]}</Badge>
          </div>
          <h1 className='text-2xl font-semibold tracking-tight'>{projeto.nome}</h1>
        </div>
      </header>

      <nav aria-label='Navegação do Projeto' className='flex flex-wrap items-center gap-2'>
        <Link
          href={`${rotaDoEspaco(espaco.id)}/projetos/${projeto.id}`}
          aria-current='page'
          className='bg-primary/15 text-primary border-primary/40 rounded-lg border px-3 py-1.5 text-sm font-medium'
        >
          Visão geral
        </Link>
        <Link
          href={`${rotaDoEspaco(espaco.id)}/tarefas?projeto_id=${projeto.id}`}
          className='border-border/60 text-muted-foreground hover:text-foreground hover:border-border inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm transition-colors'
        >
          Tarefas
        </Link>
        {ABAS_FUTURAS_PROJETO.map((aba) => (
          <button
            key={aba}
            type='button'
            aria-disabled='true'
            aria-label={`${aba} (Em breve)`}
            onClick={(e) => e.preventDefault()}
            className='border-border/60 text-muted-foreground inline-flex cursor-not-allowed items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm opacity-70'
          >
            <span>{aba}</span>
            <Badge variant='outline' className='h-4 px-1.5 text-[10px] font-normal'>
              Em breve
            </Badge>
          </button>
        ))}
      </nav>

      <div className='grid grid-cols-1 gap-5 lg:grid-cols-3'>
        <Card className='lg:col-span-2'>
          <CardHeader>
            <CardTitle className='text-base'>Detalhes do Projeto</CardTitle>
          </CardHeader>
          <CardContent className='space-y-4 text-sm'>
            <div>
              <p className='text-muted-foreground text-xs'>Descrição</p>
              <p className='mt-1'>{projeto.descricao ?? 'Nenhuma descrição informada.'}</p>
            </div>
            <div>
              <p className='text-muted-foreground text-xs'>Objetivo</p>
              <p className='mt-1'>{projeto.objetivo ?? 'Nenhum objetivo informado.'}</p>
            </div>
            <dl className='grid grid-cols-1 gap-4 pt-2 sm:grid-cols-2'>
              <div>
                <dt className='text-muted-foreground text-xs'>Metodologia</dt>
                <dd className='font-medium'>{ROTULO_METODOLOGIA_PROJETO[projeto.metodologia]}</dd>
              </div>
              <div>
                <dt className='text-muted-foreground text-xs'>Data de início</dt>
                <dd className='font-medium'>{formatarDataProjeto(projeto.data_inicio)}</dd>
              </div>
              <div>
                <dt className='text-muted-foreground text-xs'>Prazo final</dt>
                <dd className='font-medium'>
                  {projeto.prazo_final
                    ? formatarDataProjeto(projeto.prazo_final)
                    : 'Sem prazo definido'}
                </dd>
              </div>
              {projeto.estimativa_horas !== null ? (
                <div>
                  <dt className='text-muted-foreground text-xs'>Estimativa de horas</dt>
                  <dd className='font-medium'>{formatarHorasProjeto(projeto.estimativa_horas)}</dd>
                </div>
              ) : null}
              {projeto.meta_semanal_horas !== null ? (
                <div>
                  <dt className='text-muted-foreground text-xs'>Meta semanal</dt>
                  <dd className='font-medium'>
                    {formatarHorasProjeto(projeto.meta_semanal_horas)}
                  </dd>
                </div>
              ) : null}
            </dl>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className='text-base'>Recursos selecionados</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className='space-y-2.5 text-sm'>
              {RECURSOS_DE_PROJETO.map((recurso) => {
                const ativo = projeto.configuracao[recurso.chave];
                return (
                  <li
                    key={recurso.chave}
                    className='border-border/50 flex items-center justify-between gap-2 border-b pb-2 last:border-0 last:pb-0'
                  >
                    <span className='flex items-center gap-2'>
                      {ativo ? (
                        <IconCheck className='text-primary size-4 shrink-0' aria-hidden />
                      ) : (
                        <IconMinus className='text-muted-foreground size-4 shrink-0' aria-hidden />
                      )}
                      <span>{recurso.rotulo}</span>
                    </span>
                    <span className='flex items-center gap-1.5'>
                      <Badge variant={ativo ? 'default' : 'outline'}>
                        {ativo ? 'Ativado' : 'Desativado'}
                      </Badge>
                      {recurso.futura ? (
                        <Badge variant='outline' className='text-[10px] font-normal'>
                          Em breve
                        </Badge>
                      ) : null}
                    </span>
                  </li>
                );
              })}
            </ul>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function VisaoGeralCarregada({ espaco, projetoId }: { espaco: EspacoDTO; projetoId: string }) {
  const { getToken } = useAuth();
  const signOut = useSignOut();
  const [carga, setCarga] = useState<EstadoCargaProjeto>({ estado: 'carregando' });

  const executarBusca = useCallback(async (): Promise<EstadoCargaProjeto | 'saiu'> => {
    const token = await getToken();
    const res = await fetchProjeto(token, espaco.id, projetoId);
    if (res.ok) {
      return { estado: 'ok', projeto: res.projeto };
    }
    if (res.status === 401) {
      await signOut();
      return 'saiu';
    }
    if (res.status === 404) {
      return { estado: 'nao_encontrado' };
    }
    return { estado: 'erro', mensagem: res.erro.mensagem };
  }, [espaco.id, getToken, projetoId, signOut]);

  const recarregar = useCallback(() => {
    setCarga({ estado: 'carregando' });
    void executarBusca().then((proximo) => {
      if (proximo !== 'saiu') {
        setCarga(proximo);
      }
    });
  }, [executarBusca]);

  useEffect(() => {
    let ativo = true;
    void executarBusca().then((proximo) => {
      if (ativo && proximo !== 'saiu') {
        setCarga(proximo);
      }
    });
    return () => {
      ativo = false;
    };
  }, [executarBusca]);

  if (carga.estado === 'carregando') {
    return (
      <>
        <title>Carregando Projeto | NEO</title>
        <div role='status' aria-live='polite' className='space-y-4 p-6'>
          <span className='sr-only'>Carregando projeto…</span>
          <Skeleton className='h-8 w-64' />
          <Skeleton className='h-40 w-full' />
        </div>
      </>
    );
  }

  if (carga.estado === 'nao_encontrado') {
    return (
      <>
        <title>Projeto não encontrado | NEO</title>
        <ProjetoNaoEncontrado espaco={espaco} />
      </>
    );
  }

  if (carga.estado === 'erro') {
    return (
      <>
        <title>Erro ao carregar Projeto | NEO</title>
        <div className='mx-auto max-w-xl p-6'>
          <Alert variant='destructive'>
            <IconAlertCircle className='size-4' />
            <AlertTitle>Não foi possível carregar o Projeto</AlertTitle>
            <AlertDescription className='space-y-3'>
              <p>{carga.mensagem}</p>
              <Button type='button' variant='outline' size='sm' onClick={recarregar}>
                Tentar novamente
              </Button>
            </AlertDescription>
          </Alert>
        </div>
      </>
    );
  }

  return (
    <>
      <title>{`${carga.projeto.nome} | NEO`}</title>
      <ConteudoProjeto espaco={espaco} projeto={carga.projeto} />
    </>
  );
}

/** 0044 AC-6 e AC-7: visão geral do Projeto diferenciando Espaço inválido de Projeto inexistente. */
export function ProjetoVisaoGeralView({
  espacoId,
  projetoId
}: {
  espacoId: string;
  projetoId: string;
}) {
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

  return <VisaoGeralCarregada espaco={espaco} projetoId={projetoId} />;
}
