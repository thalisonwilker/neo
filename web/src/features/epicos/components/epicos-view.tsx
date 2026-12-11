'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconLoader2, IconPlus, IconStack2 } from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { fetchProjetosElegiveis } from '@/features/tarefas/api';
import type { ProjetoElegivelDTO } from '@/features/tarefas/types';
import { alterarStatusEpico, excluirEpico, listarEpicos } from '../api';
import type { EpicoDTO, StatusEpico } from '../types';
import { CardEpico } from './card-epico';
import { DialogExcluirEpico } from './dialog-excluir-epico';
import { ModalEditarEpico } from './modal-editar-epico';
import { ModalNovoEpico } from './modal-novo-epico';

interface EpicosViewProps {
  espacoId: string;
}

export function EpicosView({ espacoId }: EpicosViewProps) {
  const { getToken } = useAuth();

  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [epicos, setEpicos] = useState<EpicoDTO[]>([]);
  const [projetos, setProjetos] = useState<ProjetoElegivelDTO[]>([]);

  // Filtros
  const [filtroProjetoId, setFiltroProjetoId] = useState<string>('todos');
  const [filtroStatus, setFiltroStatus] = useState<string>('todos');

  // Modais
  const [modalNovoAberto, setModalNovoAberto] = useState(false);
  const [modalEditarAberto, setModalEditarAberto] = useState(false);
  const [dialogExcluirAberto, setDialogExcluirAberto] = useState(false);
  const [epicoSelecionado, setEpicoSelecionado] = useState<EpicoDTO | null>(null);

  const recarregarEpicos = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const token = await getToken();
      const res = await listarEpicos(token, espacoId, {
        projeto_id: filtroProjetoId,
        status: filtroStatus as StatusEpico
      });

      if (!res.ok) {
        setErro(res.erro.mensagem);
      } else {
        setEpicos(res.data);
      }
    } catch {
      setErro('Erro ao carregar épicos.');
    } finally {
      setCarregando(false);
    }
  }, [espacoId, filtroProjetoId, filtroStatus, getToken]);

  useEffect(() => {
    let ativo = true;
    void Promise.resolve().then(async () => {
      try {
        const token = await getToken();
        if (!ativo) return;
        const res = await fetchProjetosElegiveis(token, espacoId);
        if (res.ok && ativo) {
          setProjetos(res.data);
        }
      } catch {
        // falha silenciosa
      }
    });
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken]);

  useEffect(() => {
    let ativo = true;
    void (async () => {
      try {
        const token = await getToken();
        if (!ativo) return;
        const res = await listarEpicos(token, espacoId, {
          projeto_id: filtroProjetoId,
          status: filtroStatus as StatusEpico
        });
        if (!ativo) return;
        if (!res.ok) {
          setErro(res.erro.mensagem);
        } else {
          setEpicos(res.data);
          setErro(null);
        }
      } catch {
        if (ativo) setErro('Erro ao carregar épicos.');
      } finally {
        if (ativo) setCarregando(false);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, filtroProjetoId, filtroStatus, getToken]);

  const handleAlterarStatus = async (epicoId: string, novoStatus: StatusEpico) => {
    const token = await getToken();
    const res = await alterarStatusEpico(token, espacoId, epicoId, novoStatus);
    if (res.ok) {
      recarregarEpicos();
    }
  };

  const handleConfirmarExclusao = async (epicoId: string): Promise<boolean> => {
    const token = await getToken();
    const res = await excluirEpico(token, espacoId, epicoId);
    if (res.ok) {
      recarregarEpicos();
      return true;
    }
    setErro(res.erro.mensagem);
    return false;
  };

  return (
    <div className='space-y-6'>
      {/* Cabeçalho */}
      <div className='flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between'>
        <div>
          <h1 className='text-2xl font-bold tracking-tight text-foreground flex items-center gap-2'>
            <IconStack2 className='h-6 w-6 text-primary' />
            Épicos
          </h1>
          <p className='text-sm text-muted-foreground'>
            Gestão de iniciativas estratégicas e agrupamento tático de tarefas por projeto.
          </p>
        </div>

        <Button
          onClick={() => setModalNovoAberto(true)}
          disabled={projetos.length === 0}
          className='shrink-0'
        >
          <IconPlus className='h-4 w-4 mr-2' />
          Novo Épico
        </Button>
      </div>

      {/* Barra de Filtros */}
      <div className='flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 p-3 rounded-lg border bg-card/60'>
        <div className='flex items-center gap-2 w-full sm:w-auto'>
          <Select
            value={filtroStatus}
            onValueChange={(val) => {
              setCarregando(true);
              setErro(null);
              setFiltroStatus(val ?? 'todos');
            }}
          >
            <SelectTrigger className='w-full sm:w-48 text-xs'>
              <SelectValue placeholder='Status' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='todos'>Todos os status</SelectItem>
              <SelectItem value='planejamento'>Planejamento</SelectItem>
              <SelectItem value='em_andamento'>Em andamento</SelectItem>
              <SelectItem value='concluido'>Concluído</SelectItem>
              <SelectItem value='cancelado'>Cancelado</SelectItem>
            </SelectContent>
          </Select>

          <Select
            value={filtroProjetoId}
            onValueChange={(val) => {
              setCarregando(true);
              setErro(null);
              setFiltroProjetoId(val ?? 'todos');
            }}
          >
            <SelectTrigger className='w-full sm:w-60 text-xs'>
              <SelectValue placeholder='Filtrar por projeto' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='todos'>Todos os projetos</SelectItem>
              {projetos.map((p) => (
                <SelectItem key={p.id} value={p.id}>
                  {p.nome}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <span className='text-xs text-muted-foreground text-right'>
          {epicos.length} {epicos.length === 1 ? 'épico' : 'épicos'}
        </span>
      </div>

      {/* Conteúdo Principal */}
      {carregando ? (
        <div className='p-12 text-center text-muted-foreground flex flex-col items-center justify-center gap-2'>
          <IconLoader2 className='h-6 w-6 animate-spin' />
          <span>Carregando épicos...</span>
        </div>
      ) : erro ? (
        <div className='p-8 text-center text-destructive border border-destructive/20 rounded-lg bg-destructive/5'>
          <p className='font-medium'>{erro}</p>
          <Button variant='outline' size='sm' onClick={recarregarEpicos} className='mt-3'>
            Tentar novamente
          </Button>
        </div>
      ) : epicos.length === 0 ? (
        <div className='p-12 text-center rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-3'>
          <div className='h-12 w-12 rounded-full bg-muted/60 flex items-center justify-center text-muted-foreground'>
            <IconStack2 className='h-6 w-6' />
          </div>
          <div>
            <h3 className='font-semibold text-foreground text-base'>Nenhum épico cadastrado</h3>
            <p className='text-sm text-muted-foreground mt-1 max-w-sm'>
              Crie iniciativas macro vinculadas aos seus projetos para agrupar e monitorar o
              progresso das tarefas.
            </p>
          </div>
          <Button
            onClick={() => setModalNovoAberto(true)}
            disabled={projetos.length === 0}
            size='sm'
            className='mt-2'
          >
            <IconPlus className='h-4 w-4 mr-2' />
            Criar Primeiro Épico
          </Button>
        </div>
      ) : (
        <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'>
          {epicos.map((epico) => (
            <CardEpico
              key={epico.id}
              epico={epico}
              espacoId={espacoId}
              onEditar={(e) => {
                setEpicoSelecionado(e);
                setModalEditarAberto(true);
              }}
              onExcluir={(e) => {
                setEpicoSelecionado(e);
                setDialogExcluirAberto(true);
              }}
              onAlterarStatus={handleAlterarStatus}
            />
          ))}
        </div>
      )}

      {/* Modais */}
      <ModalNovoEpico
        aberto={modalNovoAberto}
        onOpenChange={setModalNovoAberto}
        espacoId={espacoId}
        projetos={projetos}
        projetoIdInicial={filtroProjetoId !== 'todos' ? filtroProjetoId : undefined}
        onEpicoCriado={recarregarEpicos}
      />

      <ModalEditarEpico
        aberto={modalEditarAberto}
        onOpenChange={setModalEditarAberto}
        espacoId={espacoId}
        epico={epicoSelecionado}
        onEpicoEditado={recarregarEpicos}
      />

      <DialogExcluirEpico
        aberto={dialogExcluirAberto}
        onOpenChange={setDialogExcluirAberto}
        epico={epicoSelecionado}
        onConfirmar={handleConfirmarExclusao}
      />
    </div>
  );
}
