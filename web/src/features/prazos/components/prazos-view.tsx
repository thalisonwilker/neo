'use client';

import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import { espacoSuportaProjetos } from '@/features/espacos/perfis';
import React, { useCallback, useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import {
  IconAlertTriangle,
  IconCalendar,
  IconChecks,
  IconClock,
  IconLoader2
} from '@tabler/icons-react';
import { Button } from '@/components/ui/button';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { fetchProjetosElegiveis } from '@/features/tarefas/api';
import type { ProjetoElegivelDTO, StatusTarefa, TarefaDTO } from '@/features/tarefas/types';
import { alterarStatusTarefa } from '@/features/tarefas/api';
import { obterPrazosConsolidados } from '../api';
import type { FiltroPeriodoPrazo, PrazosConsolidadosDTO } from '../types';
import { CardTarefaPrazo } from './card-tarefa-prazo';
import { IndicadoresPrazos } from './indicadores-prazos';

interface PrazosViewProps {
  espacoId: string;
}

export function PrazosView({ espacoId }: PrazosViewProps) {
  const { getToken } = useAuth();
  const contexto = useUsuarioNeo();
  const tipoEspaco = contexto?.usuario.espacos.find((e) => e.id === espacoId)?.tipo;
  const temProjetos = tipoEspaco ? espacoSuportaProjetos(tipoEspaco) : true;

  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [dadosPrazos, setDadosPrazos] = useState<PrazosConsolidadosDTO | null>(null);
  const [projetos, setProjetos] = useState<ProjetoElegivelDTO[]>([]);

  // Filtros
  const [filtroPeriodo, setFiltroPeriodo] = useState<FiltroPeriodoPrazo>('todos');
  const [filtroProjetoId, setFiltroProjetoId] = useState<string>('todos');

  const recarregarDados = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    try {
      const token = await getToken();
      const resPrazos = await obterPrazosConsolidados(token, espacoId, {
        projeto_id: filtroProjetoId,
        periodo: filtroPeriodo
      });

      if (!resPrazos.ok) {
        setErro(resPrazos.erro.mensagem);
      } else {
        setDadosPrazos(resPrazos.data);
      }
    } catch {
      setErro('Erro ao carregar dados de prazos.');
    } finally {
      setCarregando(false);
    }
  }, [espacoId, filtroPeriodo, filtroProjetoId, getToken]);

  useEffect(() => {
    if (!temProjetos) return;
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
        // falha silenciosa em projetos
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, getToken, temProjetos]);

  useEffect(() => {
    let ativo = true;
    void (async () => {
      try {
        const token = await getToken();
        if (!ativo) return;
        const resPrazos = await obterPrazosConsolidados(token, espacoId, {
          projeto_id: filtroProjetoId,
          periodo: filtroPeriodo
        });
        if (!ativo) return;
        if (!resPrazos.ok) {
          setErro(resPrazos.erro.mensagem);
        } else {
          setDadosPrazos(resPrazos.data);
          setErro(null);
        }
      } catch {
        if (ativo) setErro('Erro ao carregar dados de prazos.');
      } finally {
        if (ativo) setCarregando(false);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [espacoId, filtroPeriodo, filtroProjetoId, getToken]);

  const handleAlterarStatus = async (tarefaId: string, novoStatus: StatusTarefa) => {
    const token = await getToken();
    const res = await alterarStatusTarefa(token, espacoId, tarefaId, novoStatus);
    if (res.ok) {
      recarregarDados();
    }
  };

  const renderSecao = (
    titulo: string,
    tarefas: TarefaDTO[],
    icone: React.ReactNode,
    corTitulo: string
  ) => {
    if (tarefas.length === 0) return null;
    return (
      <div className='space-y-3'>
        <div className='flex items-center gap-2'>
          {icone}
          <h3 className={`font-semibold text-sm uppercase tracking-wider ${corTitulo}`}>
            {titulo} ({tarefas.length})
          </h3>
        </div>
        <div className='space-y-2'>
          {tarefas.map((tarefa) => (
            <CardTarefaPrazo
              key={tarefa.id}
              tarefa={tarefa}
              espacoId={espacoId}
              onAlterarStatus={handleAlterarStatus}
            />
          ))}
        </div>
      </div>
    );
  };

  const temTarefas =
    dadosPrazos &&
    (dadosPrazos.atrasadas.length > 0 ||
      dadosPrazos.vencem_hoje.length > 0 ||
      dadosPrazos.esta_semana.length > 0 ||
      dadosPrazos.proximos_30_dias.length > 0);

  return (
    <div className='space-y-6'>
      {/* Cabeçalho */}
      <div className='flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between'>
        <div>
          <h1 className='text-2xl font-bold tracking-tight text-foreground flex items-center gap-2'>
            <IconClock className='h-6 w-6 text-primary' />
            Central de Prazos
          </h1>
          <p className='text-sm text-muted-foreground'>
            {temProjetos
              ? 'Acompanhamento consolidado de prazos e entregas de todos os projetos do Espaço.'
              : 'Acompanhamento consolidado dos prazos das tarefas do Espaço.'}
          </p>
        </div>
      </div>

      {/* Indicadores rápidos */}
      {dadosPrazos && <IndicadoresPrazos dados={dadosPrazos} />}

      {/* Barra de Filtros */}
      <div className='flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 p-3 rounded-lg border bg-card/60'>
        <div className='flex items-center gap-1.5 overflow-x-auto pb-1 sm:pb-0'>
          <Button
            size='sm'
            variant={filtroPeriodo === 'todos' ? 'default' : 'outline'}
            onClick={() => {
              setCarregando(true);
              setErro(null);
              setFiltroPeriodo('todos');
            }}
            className='text-xs shrink-0'
          >
            Todos os Prazos
          </Button>
          <Button
            size='sm'
            variant={filtroPeriodo === 'atrasadas' ? 'default' : 'outline'}
            onClick={() => {
              setCarregando(true);
              setErro(null);
              setFiltroPeriodo('atrasadas');
            }}
            className={`text-xs shrink-0 ${
              filtroPeriodo === 'atrasadas' ? '' : 'text-destructive hover:bg-destructive/10'
            }`}
          >
            Atrasadas
          </Button>
          <Button
            size='sm'
            variant={filtroPeriodo === 'hoje' ? 'default' : 'outline'}
            onClick={() => {
              setCarregando(true);
              setErro(null);
              setFiltroPeriodo('hoje');
            }}
            className='text-xs shrink-0'
          >
            Vencem Hoje
          </Button>
          <Button
            size='sm'
            variant={filtroPeriodo === 'semana' ? 'default' : 'outline'}
            onClick={() => {
              setCarregando(true);
              setErro(null);
              setFiltroPeriodo('semana');
            }}
            className='text-xs shrink-0'
          >
            Esta Semana
          </Button>
          <Button
            size='sm'
            variant={filtroPeriodo === '30_dias' ? 'default' : 'outline'}
            onClick={() => {
              setCarregando(true);
              setErro(null);
              setFiltroPeriodo('30_dias');
            }}
            className='text-xs shrink-0'
          >
            Próximos 30 dias
          </Button>
        </div>

        {temProjetos && (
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
        )}
      </div>

      {/* Conteúdo Principal */}
      {carregando ? (
        <div className='p-12 text-center text-muted-foreground flex flex-col items-center justify-center gap-2'>
          <IconLoader2 className='h-6 w-6 animate-spin' />
          <span>Carregando prazos consolidados...</span>
        </div>
      ) : erro ? (
        <div className='p-8 text-center text-destructive border border-destructive/20 rounded-lg bg-destructive/5'>
          <p className='font-medium'>{erro}</p>
          <Button variant='outline' size='sm' onClick={recarregarDados} className='mt-3'>
            Tentar novamente
          </Button>
        </div>
      ) : !temTarefas ? (
        <div className='p-12 text-center rounded-xl border border-dashed border-border flex flex-col items-center justify-center gap-3'>
          <div className='h-12 w-12 rounded-full bg-muted/60 flex items-center justify-center text-muted-foreground'>
            <IconClock className='h-6 w-6' />
          </div>
          <div>
            <h3 className='font-semibold text-foreground text-base'>
              Nenhuma tarefa com prazo encontrada
            </h3>
            <p className='text-sm text-muted-foreground mt-1 max-w-sm'>
              Defina prazos finais nas tarefas para acompanhar os vencimentos aqui.
            </p>
          </div>
        </div>
      ) : (
        <div className='space-y-6'>
          {(filtroPeriodo === 'todos' || filtroPeriodo === 'atrasadas') &&
            renderSecao(
              'Atrasadas',
              dadosPrazos?.atrasadas ?? [],
              <IconAlertTriangle className='h-4 w-4 text-destructive' />,
              'text-destructive'
            )}

          {(filtroPeriodo === 'todos' || filtroPeriodo === 'hoje') &&
            renderSecao(
              'Vencem Hoje',
              dadosPrazos?.vencem_hoje ?? [],
              <IconCalendar className='h-4 w-4 text-amber-500' />,
              'text-amber-500'
            )}

          {(filtroPeriodo === 'todos' || filtroPeriodo === 'semana') &&
            renderSecao(
              'Esta Semana',
              dadosPrazos?.esta_semana ?? [],
              <IconChecks className='h-4 w-4 text-blue-500' />,
              'text-blue-500'
            )}

          {(filtroPeriodo === 'todos' || filtroPeriodo === '30_dias') &&
            renderSecao(
              'Próximos 30 dias',
              dadosPrazos?.proximos_30_dias ?? [],
              <IconClock className='h-4 w-4 text-muted-foreground' />,
              'text-muted-foreground'
            )}
        </div>
      )}
    </div>
  );
}
