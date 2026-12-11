'use client';

import * as React from 'react';
import { useAuth } from '@/features/auth/session';
import {
  IconAlertCircle,
  IconLayoutKanban,
  IconList,
  IconPlus,
  IconRefresh
} from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { espacoSuportaProjetos } from '@/features/espacos/perfis';
import {
  alterarStatusTarefa,
  criarTarefa,
  editarTarefa,
  excluirTarefa,
  fetchProjetosElegiveis,
  fetchTarefas,
  transferirTarefa
} from '../api';
import type {
  CriarTarefaPayload,
  EditarTarefaPayload,
  IndicadoresTarefasDTO,
  ListaTarefasDTO,
  PrioridadeTarefa,
  ProjetoElegivelDTO,
  StatusTarefa,
  TarefaDTO
} from '../types';
import { DialogExcluirTarefa } from './dialog-excluir-tarefa';
import { DialogTransferirTarefa } from './dialog-transferir-tarefa';
import { IndicadoresTarefasCards } from './indicadores-tarefas-cards';
import { ModalEditarTarefa } from './modal-editar-tarefa';
import { ModalNovaTarefa } from './modal-nova-tarefa';
import { TarefasFiltrosBar, type FiltrosTarefasValores } from './tarefas-filtros-bar';
import { TarefasKanbanBoard } from './tarefas-kanban-board';
import { TarefasTabelaCompacta } from './tarefas-tabela-compacta';

export interface TarefasViewProps {
  espacoId: string;
  projetoIdInicial?: string;
  tarefasIniciais?: ListaTarefasDTO;
  projetosElegiveisIniciais?: ProjetoElegivelDTO[];
}

export function TarefasView({
  espacoId,
  projetoIdInicial,
  tarefasIniciais,
  projetosElegiveisIniciais
}: TarefasViewProps) {
  const contexto = useUsuarioNeo();
  const espaco = contexto?.usuario.espacos.find((e) => e.id === espacoId) ?? null;
  const { getToken } = useAuth();
  const exigeProjeto = espaco ? espacoSuportaProjetos(espaco.tipo) : true;

  const [filtros, setFiltros] = React.useState<FiltrosTarefasValores>({
    busca: '',
    projetoId: projetoIdInicial || 'todos',
    status: 'todos',
    prioridade: 'todos'
  });

  const [modoVisualizacao, setModoVisualizacao] = React.useState<'lista' | 'kanban'>('lista');
  const [pagina, setPagina] = React.useState(1);
  const [carregando, setCarregando] = React.useState(!tarefasIniciais);
  const [erro, setErro] = React.useState<string | null>(null);

  const [tarefasData, setTarefasData] = React.useState<ListaTarefasDTO | null>(
    tarefasIniciais || null
  );
  const [projetosElegiveis, setProjetosElegiveis] = React.useState<ProjetoElegivelDTO[]>(
    projetosElegiveisIniciais || []
  );

  // Modals state
  const [modalNovaAberta, setModalNovaAberta] = React.useState(false);
  const [tarefaEditando, setTarefaEditando] = React.useState<TarefaDTO | null>(null);
  const [tarefaTransferindo, setTarefaTransferindo] = React.useState<TarefaDTO | null>(null);
  const [tarefaExcluindo, setTarefaExcluindo] = React.useState<TarefaDTO | null>(null);

  const recarregarTarefas = React.useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const token = await getToken();
      const res = await fetchTarefas(token, espacoId, {
        projeto_id: filtros.projetoId !== 'todos' ? filtros.projetoId : undefined,
        busca: filtros.busca.trim() || undefined,
        status: filtros.status !== 'todos' ? (filtros.status as StatusTarefa) : undefined,
        prioridade:
          filtros.prioridade !== 'todos' ? (filtros.prioridade as PrioridadeTarefa) : undefined,
        pagina,
        tamanho_pagina: 20
      });

      if (res.ok) {
        setTarefasData(res.data);
      } else {
        setErro(res.erro.mensagem || 'Não foi possível carregar as tarefas.');
      }
    } catch {
      setErro('Erro de conexão ao carregar as tarefas.');
    } finally {
      setCarregando(false);
    }
  }, [espacoId, filtros, pagina, getToken]);

  React.useEffect(() => {
    if (!exigeProjeto) return;
    let ativo = true;
    void (async () => {
      const token = await getToken();
      if (!ativo) return;
      try {
        const res = await fetchProjetosElegiveis(token, espacoId);
        if (res.ok && ativo) {
          setProjetosElegiveis(res.data);
        }
      } catch {
        // falha silenciosa em projetos elegíveis não bloqueia a página
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, exigeProjeto]);

  React.useEffect(() => {
    let ativo = true;
    void (async () => {
      const token = await getToken();
      if (!ativo) return;
      try {
        const res = await fetchTarefas(token, espacoId, {
          projeto_id: filtros.projetoId !== 'todos' ? filtros.projetoId : undefined,
          busca: filtros.busca.trim() || undefined,
          status: filtros.status !== 'todos' ? (filtros.status as StatusTarefa) : undefined,
          prioridade:
            filtros.prioridade !== 'todos' ? (filtros.prioridade as PrioridadeTarefa) : undefined,
          pagina,
          tamanho_pagina: 20
        });

        if (!ativo) return;
        if (res.ok) {
          setTarefasData(res.data);
          setErro(null);
        } else {
          setErro(res.erro.mensagem || 'Não foi possível carregar as tarefas.');
        }
      } catch {
        if (ativo) setErro('Erro de conexão ao carregar as tarefas.');
      } finally {
        if (ativo) setCarregando(false);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, filtros, pagina, getToken]);

  const handleMudarFiltros = (novos: Partial<FiltrosTarefasValores>) => {
    setFiltros((prev) => ({ ...prev, ...novos }));
    setPagina(1);
  };

  const handleLimparFiltros = () => {
    setFiltros({
      busca: '',
      projetoId: 'todos',
      status: 'todos',
      prioridade: 'todos'
    });
    setPagina(1);
  };

  const handleAlterarStatus = async (tarefaId: string, novoStatus: StatusTarefa) => {
    try {
      const token = await getToken();
      const res = await alterarStatusTarefa(token, espacoId, tarefaId, novoStatus);
      if (res.ok) {
        // Atualiza a listagem e os indicadores
        void recarregarTarefas();
      }
    } catch {
      // erro tratado no reload
    }
  };

  const handleCriarTarefa = async (
    payload: CriarTarefaPayload,
    chaveIdempotencia: string
  ): Promise<boolean> => {
    try {
      const token = await getToken();
      const res = await criarTarefa(token, espacoId, payload, chaveIdempotencia);
      if (res.ok) {
        void recarregarTarefas();
        return true;
      }
      setErro(res.erro.mensagem);
      return false;
    } catch {
      setErro('Erro de conexão ao criar tarefa.');
      return false;
    }
  };

  const handleSalvarEdicao = async (
    tarefaId: string,
    payload: EditarTarefaPayload
  ): Promise<boolean> => {
    try {
      const token = await getToken();
      const res = await editarTarefa(token, espacoId, tarefaId, payload);
      if (res.ok) {
        void recarregarTarefas();
        return true;
      }
      setErro(res.erro.mensagem);
      return false;
    } catch {
      setErro('Erro de conexão ao editar tarefa.');
      return false;
    }
  };

  const handleConfirmarTransferencia = async (
    tarefaId: string,
    novoProjetoId: string
  ): Promise<boolean> => {
    try {
      const token = await getToken();
      const res = await transferirTarefa(token, espacoId, tarefaId, novoProjetoId);
      if (res.ok) {
        void recarregarTarefas();
        return true;
      }
      setErro(res.erro.mensagem);
      return false;
    } catch {
      setErro('Erro de conexão ao transferir tarefa.');
      return false;
    }
  };

  const handleConfirmarExclusao = async (tarefaId: string): Promise<boolean> => {
    try {
      const token = await getToken();
      const res = await excluirTarefa(token, espacoId, tarefaId);
      if (res.ok) {
        void recarregarTarefas();
        return true;
      }
      setErro(res.erro.mensagem);
      return false;
    } catch {
      setErro('Erro de conexão ao excluir tarefa.');
      return false;
    }
  };

  if (!espaco) {
    return (
      <>
        <title>Espaço não encontrado | NEO</title>
        <EspacoNaoEncontrado />
      </>
    );
  }

  const indicadores: IndicadoresTarefasDTO = tarefasData?.indicadores || {
    total: 0,
    pendentes: 0,
    em_andamento: 0,
    bloqueadas: 0,
    concluidas: 0,
    canceladas: 0,
    atrasadas: 0,
    percentual_conclusao: 0
  };

  return (
    <>
      <title>Tarefas | {espaco.nome} | NEO</title>
      <div className='flex flex-col gap-6 max-w-5xl mx-auto w-full p-4 md:p-6'>
        {/* Cabeçalho da página */}
        <div className='flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b pb-4'>
          <div className='space-y-1'>
            <h1 className='text-2xl font-bold tracking-tight text-foreground'>Tarefas</h1>
            <p className='text-xs text-muted-foreground'>
              {exigeProjeto
                ? `Gestão centralizada das tarefas vinculadas aos projetos do Espaço ${espaco.nome}.`
                : `Todas as tarefas do Espaço ${espaco.nome}, sem projetos: crie, priorize e acompanhe prazos.`}
            </p>
          </div>

          <div className='flex items-center gap-2.5 shrink-0 self-start sm:self-center'>
            {/* Alternador Lista / Kanban */}
            <div
              role='group'
              aria-label='Modo de visualização'
              className='flex items-center rounded-lg border border-border/60 bg-muted/30 p-0.5'
            >
              <Button
                variant={modoVisualizacao === 'lista' ? 'secondary' : 'ghost'}
                size='sm'
                onClick={() => setModoVisualizacao('lista')}
                className='h-8 px-2.5 text-xs gap-1.5'
                aria-pressed={modoVisualizacao === 'lista'}
              >
                <IconList className='size-3.5' />
                <span>Lista</span>
              </Button>
              <Button
                variant={modoVisualizacao === 'kanban' ? 'secondary' : 'ghost'}
                size='sm'
                onClick={() => setModoVisualizacao('kanban')}
                className='h-8 px-2.5 text-xs gap-1.5'
                aria-pressed={modoVisualizacao === 'kanban'}
              >
                <IconLayoutKanban className='size-3.5' />
                <span>Kanban</span>
              </Button>
            </div>

            <Button size='sm' onClick={() => setModalNovaAberta(true)} className='gap-1.5'>
              <IconPlus className='size-4' />
              <span>Nova Tarefa</span>
            </Button>
          </div>
        </div>

        {/* Indicadores Consolidados */}
        <IndicadoresTarefasCards indicadores={indicadores} />

        {/* Barra de Filtros */}
        <TarefasFiltrosBar
          filtros={filtros}
          projetosElegiveis={projetosElegiveis}
          exibirFiltroProjeto={exigeProjeto}
          aoMudar={handleMudarFiltros}
          aoLimpar={handleLimparFiltros}
          carregando={carregando}
        />

        {/* Conteúdo da listagem: Skeleton, Erro ou Tabela */}
        <div className='min-h-[260px]'>
          {carregando && !tarefasData ? (
            <div className='space-y-3' role='status' aria-live='polite'>
              <Skeleton className='h-10 w-full' />
              <Skeleton className='h-12 w-full' />
              <Skeleton className='h-12 w-full' />
              <Skeleton className='h-12 w-full' />
            </div>
          ) : erro ? (
            <Card className='flex flex-col items-center justify-center p-8 text-center border-destructive/30 bg-destructive/5'>
              <IconAlertCircle className='size-8 text-destructive mb-2' />
              <h3 className='text-sm font-semibold text-foreground'>
                Não foi possível carregar as tarefas
              </h3>
              <p className='text-xs text-muted-foreground mt-1 max-w-sm'>{erro}</p>
              <Button
                variant='outline'
                size='sm'
                onClick={() => void recarregarTarefas()}
                className='mt-4 gap-1.5'
              >
                <IconRefresh className='size-3.5' />
                <span>Tentar novamente</span>
              </Button>
            </Card>
          ) : tarefasData ? (
            modoVisualizacao === 'lista' ? (
              <TarefasTabelaCompacta
                tarefas={tarefasData.itens}
                total={tarefasData.total}
                pagina={tarefasData.pagina}
                tamanhoPagina={tarefasData.tamanho_pagina}
                paginas={tarefasData.paginas}
                aoMudarPagina={(p) => setPagina(p)}
                aoAlterarStatus={handleAlterarStatus}
                aoEditar={(t) => setTarefaEditando(t)}
                aoTransferir={exigeProjeto ? (t) => setTarefaTransferindo(t) : undefined}
                aoExcluir={(t) => setTarefaExcluindo(t)}
                carregando={carregando}
              />
            ) : (
              <TarefasKanbanBoard
                tarefas={tarefasData.itens}
                aoAlterarStatus={handleAlterarStatus}
                aoEditar={(t) => setTarefaEditando(t)}
                aoTransferir={exigeProjeto ? (t) => setTarefaTransferindo(t) : undefined}
                aoExcluir={(t) => setTarefaExcluindo(t)}
                carregando={carregando}
              />
            )
          ) : null}
        </div>

        {/* Modais */}
        <ModalNovaTarefa
          aberto={modalNovaAberta}
          espacoId={espacoId}
          projetosElegiveis={projetosElegiveis}
          exigeProjeto={exigeProjeto}
          projetoIdInicial={filtros.projetoId !== 'todos' ? filtros.projetoId : undefined}
          aoFechar={() => setModalNovaAberta(false)}
          aoCriar={handleCriarTarefa}
        />

        <ModalEditarTarefa
          espacoId={espacoId}
          tarefa={tarefaEditando}
          aoFechar={() => setTarefaEditando(null)}
          aoSalvar={handleSalvarEdicao}
        />

        <DialogTransferirTarefa
          tarefa={tarefaTransferindo}
          projetosElegiveis={projetosElegiveis}
          aoFechar={() => setTarefaTransferindo(null)}
          aoTransferir={handleConfirmarTransferencia}
        />

        <DialogExcluirTarefa
          tarefa={tarefaExcluindo}
          aoFechar={() => setTarefaExcluindo(null)}
          aoConfirmarExcluir={handleConfirmarExclusao}
        />
      </div>
    </>
  );
}
