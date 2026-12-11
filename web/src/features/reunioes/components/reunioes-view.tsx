'use client';

import React, { useCallback, useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { IconCalendar, IconHistory, IconLoader2, IconPlus } from '@tabler/icons-react';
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
import { alterarStatusReuniao, excluirReuniao, listarReunioes } from '../api';
import type { ReuniaoDTO, StatusReuniao } from '../types';
import { CardReuniao } from './card-reuniao';
import { DialogExcluirReuniao } from './dialog-excluir-reuniao';
import { ModalEditarReuniao } from './modal-editar-reuniao';
import { ModalNovaReuniao } from './modal-nova-reuniao';

interface ReunioesViewProps {
  espacoId: string;
}

export function ReunioesView({ espacoId }: ReunioesViewProps) {
  const { getToken } = useAuth();

  const [abaAtiva, setAbaAtiva] = useState<'proximas' | 'historico'>('proximas');
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [reunioes, setReunioes] = useState<ReuniaoDTO[]>([]);
  const [projetos, setProjetos] = useState<ProjetoElegivelDTO[]>([]);

  // Filtros
  const [filtroProjetoId, setFiltroProjetoId] = useState<string>('todos');

  // Modais
  const [modalNovoAberto, setModalNovoAberto] = useState(false);
  const [modalEditarAberto, setModalEditarAberto] = useState(false);
  const [dialogExcluirAberto, setDialogExcluirAberto] = useState(false);
  const [reuniaoSelecionada, setReuniaoSelecionada] = useState<ReuniaoDTO | null>(null);

  const recarregarReunioes = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const token = await getToken();
      const res = await listarReunioes(token, espacoId, {
        projeto_id: filtroProjetoId
      });

      if (!res.ok) {
        setErro(res.erro.mensagem);
      } else {
        setReunioes(res.data);
      }
    } catch {
      setErro('Erro ao carregar reuniões.');
    } finally {
      setCarregando(false);
    }
  }, [espacoId, filtroProjetoId, getToken]);

  useEffect(() => {
    let ativo = true;
    void (async () => {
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
    })();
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
        const res = await listarReunioes(token, espacoId, {
          projeto_id: filtroProjetoId
        });
        if (!ativo) return;
        if (!res.ok) {
          setErro(res.erro.mensagem);
        } else {
          setReunioes(res.data);
          setErro(null);
        }
      } catch {
        if (ativo) setErro('Erro ao carregar reuniões.');
      } finally {
        if (ativo) setCarregando(false);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, filtroProjetoId, getToken]);

  const handleAlterarStatus = async (reuniaoId: string, novoStatus: StatusReuniao) => {
    const token = await getToken();
    const res = await alterarStatusReuniao(token, espacoId, reuniaoId, novoStatus);
    if (res.ok) {
      void recarregarReunioes();
    }
  };

  const handleConfirmarExclusao = async (reuniaoId: string): Promise<boolean> => {
    const token = await getToken();
    const res = await excluirReuniao(token, espacoId, reuniaoId);
    if (res.ok) {
      void recarregarReunioes();
      return true;
    }
    setErro(res.erro.mensagem);
    return false;
  };

  // Separação em Próximas vs Histórico
  const reunioesProximas = reunioes.filter((r) => r.status === 'agendada');
  const reunioesHistorico = reunioes.filter(
    (r) => r.status === 'realizada' || r.status === 'cancelada'
  );

  const itensExibidos = abaAtiva === 'proximas' ? reunioesProximas : reunioesHistorico;

  return (
    <div className='space-y-6'>
      {/* Cabeçalho */}
      <div className='flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between'>
        <div>
          <h1 className='text-2xl font-bold tracking-tight text-foreground flex items-center gap-2'>
            <IconCalendar className='h-6 w-6 text-primary' />
            Reuniões & Agenda
          </h1>
          <p className='text-sm text-muted-foreground'>
            Acompanhe encontros síncronos, acesse chamadas de vídeo e consulte pautas contextuais.
          </p>
        </div>

        <Button
          onClick={() => setModalNovoAberto(true)}
          className='shrink-0'
          aria-label='Nova Reunião'
        >
          <IconPlus className='h-4 w-4 mr-2' />
          Agendar Reunião
        </Button>
      </div>

      {/* Barra de Filtros e Segmentação por Abas */}
      <div className='flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 p-3 rounded-lg border bg-card/60'>
        <div className='flex items-center gap-1.5 overflow-x-auto'>
          <Button
            size='sm'
            variant={abaAtiva === 'proximas' ? 'default' : 'outline'}
            onClick={() => setAbaAtiva('proximas')}
            className='text-xs shrink-0 gap-1.5'
          >
            <IconCalendar className='h-3.5 w-3.5' />
            Próximas Reuniões ({reunioesProximas.length})
          </Button>
          <Button
            size='sm'
            variant={abaAtiva === 'historico' ? 'default' : 'outline'}
            onClick={() => setAbaAtiva('historico')}
            className='text-xs shrink-0 gap-1.5'
          >
            <IconHistory className='h-3.5 w-3.5' />
            Histórico / Realizadas ({reunioesHistorico.length})
          </Button>
        </div>

        <div className='w-full sm:w-64'>
          <Select
            value={filtroProjetoId}
            onValueChange={(val) => {
              setCarregando(true);
              setErro(null);
              setFiltroProjetoId(val ?? 'todos');
            }}
          >
            <SelectTrigger className='w-full text-xs'>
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
      </div>

      {/* Conteúdo Principal */}
      {carregando ? (
        <div className='p-12 text-center text-muted-foreground flex flex-col items-center justify-center gap-2'>
          <IconLoader2 className='h-6 w-6 animate-spin' />
          <span>Carregando reuniões...</span>
        </div>
      ) : erro ? (
        <div className='p-8 text-center text-destructive border border-destructive/20 rounded-lg bg-destructive/5'>
          <p className='font-medium'>{erro}</p>
          <Button variant='outline' size='sm' onClick={recarregarReunioes} className='mt-3'>
            Tentar novamente
          </Button>
        </div>
      ) : itensExibidos.length === 0 ? (
        <div className='p-12 text-center rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-3'>
          <div className='h-12 w-12 rounded-full bg-muted/60 flex items-center justify-center text-muted-foreground'>
            <IconCalendar className='h-6 w-6' />
          </div>
          <div>
            <h3 className='font-semibold text-foreground text-base'>
              {abaAtiva === 'proximas'
                ? 'Nenhuma reunião agendada'
                : 'Nenhuma reunião no histórico'}
            </h3>
            <p className='text-sm text-muted-foreground mt-1 max-w-sm'>
              {abaAtiva === 'proximas'
                ? 'Agende chamadas ou encontros síncronos para alinhar os projetos do Espaço.'
                : 'Reuniões concluídas ou canceladas serão listadas aqui para consulta de pauta.'}
            </p>
          </div>
          {abaAtiva === 'proximas' && (
            <Button onClick={() => setModalNovoAberto(true)} size='sm' className='mt-2'>
              <IconPlus className='h-4 w-4 mr-2' />
              Agendar Primeira Reunião
            </Button>
          )}
        </div>
      ) : (
        <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'>
          {itensExibidos.map((reuniao) => (
            <CardReuniao
              key={reuniao.id}
              reuniao={reuniao}
              espacoId={espacoId}
              onEditar={(r) => {
                setReuniaoSelecionada(r);
                setModalEditarAberto(true);
              }}
              onExcluir={(r) => {
                setReuniaoSelecionada(r);
                setDialogExcluirAberto(true);
              }}
              onAlterarStatus={handleAlterarStatus}
            />
          ))}
        </div>
      )}

      {/* Modais */}
      <ModalNovaReuniao
        aberto={modalNovoAberto}
        onOpenChange={setModalNovoAberto}
        espacoId={espacoId}
        projetos={projetos}
        projetoIdInicial={filtroProjetoId !== 'todos' ? filtroProjetoId : undefined}
        onReuniaoCriada={recarregarReunioes}
      />

      <ModalEditarReuniao
        aberto={modalEditarAberto}
        onOpenChange={setModalEditarAberto}
        espacoId={espacoId}
        reuniao={reuniaoSelecionada}
        projetos={projetos}
        onReuniaoEditada={recarregarReunioes}
      />

      <DialogExcluirReuniao
        aberto={dialogExcluirAberto}
        onOpenChange={setDialogExcluirAberto}
        reuniao={reuniaoSelecionada}
        onConfirmar={handleConfirmarExclusao}
      />
    </div>
  );
}
