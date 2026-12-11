'use client';

import * as React from 'react';
import Link from 'next/link';
import { useAuth } from '@/features/auth/session';
import {
  IconAlertCircle,
  IconChevronLeft,
  IconChevronRight,
  IconPlus,
  IconRefresh
} from '@tabler/icons-react';

import { Badge } from '@/components/ui/badge';
import { Button, buttonVariants } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { cn } from '@/lib/utils';
import {
  type ListaProjetosDTO,
  type StatusProjeto,
  type TipoProjeto,
  fetchProjetos
} from '@/lib/api';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import { espacoSuportaProjetos } from '@/features/espacos/perfis';
import { TipoEspacoNaoSuportado } from './criar-projeto-wizard';
import { ProjetoCardCompacto } from './projeto-card-compacto';
import { ProjetoEmptyState } from './projeto-empty-state';
import { type FiltrosProjetoValores, ProjetoFiltros } from './projeto-filtros';
import { ProjetoListaSkeleton } from './projeto-lista-skeleton';

export interface ProjetoListaViewProps {
  espacoId: string;
  token: string | null;
  /** Injeção para testes ou SSR */
  listaInicial?: ListaProjetosDTO;
  fetchFn?: typeof fetchProjetos;
  filtrosIniciais?: Partial<FiltrosProjetoValores>;
}

const FILTROS_PADRAO: FiltrosProjetoValores = {
  busca: '',
  status: 'todos',
  tipo: 'todos',
  ordenarPor: 'atualizado_em',
  ordem: 'desc'
};

export function ProjetoListaView({
  espacoId,
  token,
  listaInicial,
  fetchFn = fetchProjetos,
  filtrosIniciais
}: ProjetoListaViewProps) {
  const [filtros, setFiltros] = React.useState<FiltrosProjetoValores>(() => ({
    ...FILTROS_PADRAO,
    ...filtrosIniciais
  }));
  const [pagina, setPagina] = React.useState(1);
  const [carregando, setCarregando] = React.useState(!listaInicial);
  const [erro, setErro] = React.useState<string | null>(null);
  const [dados, setDados] = React.useState<ListaProjetosDTO | null>(listaInicial ?? null);
  const primeiraMontagemRef = React.useRef(true);

  const carregar = React.useCallback(async () => {
    setCarregando(true);
    setErro(null);

    const res = await fetchFn(token, espacoId, {
      busca: filtros.busca.trim() || undefined,
      status: filtros.status !== 'todos' ? (filtros.status as StatusProjeto) : undefined,
      tipo: filtros.tipo !== 'todos' ? (filtros.tipo as TipoProjeto) : undefined,
      ordenar_por: filtros.ordenarPor,
      ordem: filtros.ordem,
      pagina,
      tamanho_pagina: 20
    });

    if (res.ok) {
      setDados(res.lista);
    } else {
      setErro(res.erro.mensagem || 'Falha ao carregar a lista de projetos.');
    }
    setCarregando(false);
  }, [espacoId, token, filtros, pagina, fetchFn]);

  // Carrega da API sempre que filtros ou pagina mudarem
  React.useEffect(() => {
    if (primeiraMontagemRef.current) {
      primeiraMontagemRef.current = false;
      if (listaInicial) {
        return;
      }
    }

    void carregar();
  }, [carregar, listaInicial]);

  // Alterar filtros reseta obrigatoriamente para a página 1 (AC-4)
  const aoMudarFiltros = (novos: FiltrosProjetoValores) => {
    setFiltros(novos);
    setPagina(1);
  };

  const aoLimparFiltros = () => {
    setFiltros(FILTROS_PADRAO);
    setPagina(1);
  };

  const recarregar = () => {
    void carregar();
  };

  const totalGeral = dados?.total_geral ?? 0;
  const totalFiltrado = dados?.total_filtrado ?? 0;
  const totalAtivos = dados?.total_ativos ?? 0;
  const totalPaginas = dados?.total_paginas ?? 1;

  return (
    <div className='flex flex-col gap-6 max-w-5xl mx-auto w-full'>
      {/* Cabeçalho da página com título, 3 contadores e botão Novo Projeto */}
      <div className='flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b pb-4'>
        <div className='space-y-1'>
          <div className='flex flex-wrap items-center gap-2.5'>
            <h1 className='text-2xl font-bold tracking-tight text-foreground'>Todos os Projetos</h1>
            {dados && (
              <div className='flex items-center gap-1.5' data-testid='contadores-projetos'>
                <Badge
                  variant='outline'
                  className='text-xs font-normal'
                  title='Total geral de projetos no espaço'
                >
                  {totalGeral} {totalGeral === 1 ? 'projeto' : 'projetos'}
                </Badge>
                <Badge
                  variant='secondary'
                  className='text-xs font-normal'
                  title='Projetos correspondentes aos filtros ativos'
                >
                  {totalFiltrado} {totalFiltrado === 1 ? 'filtrado' : 'filtrados'}
                </Badge>
                <Badge
                  variant='default'
                  className='text-xs font-normal bg-emerald-600/90 hover:bg-emerald-600'
                  title='Projetos com status em planejamento, em andamento ou pausado'
                >
                  {totalAtivos} {totalAtivos === 1 ? 'ativo' : 'ativos'}
                </Badge>
              </div>
            )}
          </div>
          <p className='text-xs text-muted-foreground'>
            Gestão consolidada, acompanhamento operacional e visão rápida de todos os projetos do
            Espaço.
          </p>
        </div>

        <Link
          href={`/dashboard/espacos/${espacoId}/projetos/novo`}
          className={cn(
            buttonVariants({ size: 'sm' }),
            'gap-1.5 shrink-0 self-start sm:self-center'
          )}
        >
          <IconPlus className='size-4' />
          <span>Novo Projeto</span>
        </Link>
      </div>

      {/* Barra de Filtros e Busca */}
      <ProjetoFiltros
        filtros={filtros}
        aoMudar={aoMudarFiltros}
        aoLimpar={aoLimparFiltros}
        carregando={carregando}
      />

      {/* Conteúdo da listagem: Skeleton, Erro, Vazio ou Lista */}
      <div className='min-h-[280px]'>
        {carregando ? (
          <ProjetoListaSkeleton quantidade={3} />
        ) : erro ? (
          <Card className='flex flex-col items-center justify-center p-8 text-center border-destructive/30 bg-destructive/5'>
            <IconAlertCircle className='size-8 text-destructive mb-2' />
            <h3 className='text-sm font-semibold text-foreground'>
              Não foi possível carregar os projetos
            </h3>
            <p className='text-xs text-muted-foreground mt-1 max-w-sm'>{erro}</p>
            <Button variant='outline' size='sm' onClick={recarregar} className='mt-4 gap-1.5'>
              <IconRefresh className='size-3.5' />
              <span>Tentar novamente</span>
            </Button>
          </Card>
        ) : dados && totalGeral === 0 ? (
          <ProjetoEmptyState modo='sem_projetos' espacoId={espacoId} />
        ) : dados && totalFiltrado === 0 ? (
          <ProjetoEmptyState modo='sem_resultados' aoLimparFiltros={aoLimparFiltros} />
        ) : dados ? (
          <div className='flex flex-col gap-3' data-testid='projetos-lista-cards'>
            {dados.itens.map((projeto) => (
              <ProjetoCardCompacto key={projeto.id} projeto={projeto} espacoId={espacoId} />
            ))}
          </div>
        ) : null}
      </div>

      {/* Paginação padronizada */}
      {dados && totalPaginas > 1 && !carregando && (
        <div className='flex items-center justify-between border-t pt-4 text-xs text-muted-foreground'>
          <span>
            Página <strong className='text-foreground'>{pagina}</strong> de{' '}
            <strong className='text-foreground'>{totalPaginas}</strong>
          </span>

          <div className='flex items-center gap-1.5'>
            <Button
              variant='outline'
              size='sm'
              onClick={() => setPagina((p) => Math.max(1, p - 1))}
              disabled={pagina <= 1}
              className='h-8 px-2.5 gap-1'
              aria-label='Ir para página anterior'
            >
              <IconChevronLeft className='size-3.5' />
              <span className='hidden sm:inline'>Anterior</span>
            </Button>

            <Button
              variant='outline'
              size='sm'
              onClick={() => setPagina((p) => Math.min(totalPaginas, p + 1))}
              disabled={pagina >= totalPaginas}
              className='h-8 px-2.5 gap-1'
              aria-label='Ir para próxima página'
            >
              <span className='hidden sm:inline'>Próxima</span>
              <IconChevronRight className='size-3.5' />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

/** 0045 AC-1: view da listagem de Projetos com validação do Espaço e token Clerk. */
export function TodosOsProjetosView({
  espacoId,
  listaInicial,
  fetchFn
}: {
  espacoId: string;
  listaInicial?: ListaProjetosDTO;
  fetchFn?: typeof fetchProjetos;
}) {
  const contexto = useUsuarioNeo();
  const espaco = contexto?.usuario.espacos.find((e) => e.id === espacoId) ?? null;
  const { getToken } = useAuth();
  const [token, setToken] = React.useState<string | null>(null);
  const [tokenCarregado, setTokenCarregado] = React.useState(false);

  React.useEffect(() => {
    let ativo = true;
    void getToken().then((t) => {
      if (ativo) {
        setToken(t);
        setTokenCarregado(true);
      }
    });
    return () => {
      ativo = false;
    };
  }, [getToken]);

  if (!espaco) {
    return (
      <>
        <title>Espaço não encontrado | NEO</title>
        <EspacoNaoEncontrado />
      </>
    );
  }

  if (!espacoSuportaProjetos(espaco.tipo)) {
    return (
      <>
        <title>Acesso indisponível | NEO</title>
        <TipoEspacoNaoSuportado espaco={espaco} />
      </>
    );
  }

  return (
    <>
      <title>Todos os Projetos | NEO</title>
      {tokenCarregado || listaInicial ? (
        <ProjetoListaView
          espacoId={espacoId}
          token={token}
          listaInicial={listaInicial}
          fetchFn={fetchFn}
        />
      ) : (
        <div className='p-4 md:p-6'>
          <ProjetoListaSkeleton />
        </div>
      )}
    </>
  );
}
