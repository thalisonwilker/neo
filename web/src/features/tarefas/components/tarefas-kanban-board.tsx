'use client';

import * as React from 'react';
import {
  IconAlertTriangle,
  IconArrowsExchange,
  IconCalendar,
  IconClock,
  IconDotsVertical,
  IconEdit,
  IconFolder,
  IconGripVertical,
  IconTrash
} from '@tabler/icons-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu';
import {
  formatarDataTarefa,
  formatarHorasTarefa,
  isTarefaAtrasada,
  ROTULO_PRIORIDADE_TAREFA,
  VARIANTE_PRIORIDADE_TAREFA
} from '../tarefa-rules';
import type { StatusTarefa, TarefaDTO } from '../types';

interface TarefasKanbanBoardProps {
  tarefas: TarefaDTO[];
  aoAlterarStatus: (tarefaId: string, novoStatus: StatusTarefa) => Promise<void>;
  aoEditar: (tarefa: TarefaDTO) => void;
  aoTransferir?: (tarefa: TarefaDTO) => void;
  aoExcluir: (tarefa: TarefaDTO) => void;
  carregando?: boolean;
}

const COLUNAS_KANBAN: readonly {
  status: StatusTarefa;
  titulo: string;
  corBorda: string;
  corBadge: string;
}[] = [
  {
    status: 'pendente',
    titulo: 'Pendente',
    corBorda: 'border-amber-500/30',
    corBadge: 'bg-amber-500/15 text-amber-500 border-amber-500/30'
  },
  {
    status: 'em_andamento',
    titulo: 'Em andamento',
    corBorda: 'border-sky-500/30',
    corBadge: 'bg-sky-500/15 text-sky-500 border-sky-500/30'
  },
  {
    status: 'bloqueada',
    titulo: 'Bloqueada',
    corBorda: 'border-rose-500/30',
    corBadge: 'bg-rose-500/15 text-rose-500 border-rose-500/30'
  },
  {
    status: 'concluida',
    titulo: 'Concluída',
    corBorda: 'border-emerald-500/30',
    corBadge: 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30'
  },
  {
    status: 'cancelada',
    titulo: 'Cancelada',
    corBorda: 'border-muted/40',
    corBadge: 'bg-muted/30 text-muted-foreground border-muted/40'
  }
];

export function TarefasKanbanBoard({
  tarefas,
  aoAlterarStatus,
  aoEditar,
  aoTransferir,
  aoExcluir,
  carregando
}: TarefasKanbanBoardProps) {
  const [arrastandoId, setArrastandoId] = React.useState<string | null>(null);
  const [colunaSobre, setColunaSobre] = React.useState<StatusTarefa | null>(null);

  const tarefasPorStatus = React.useMemo(() => {
    const mapa: Record<StatusTarefa, TarefaDTO[]> = {
      pendente: [],
      em_andamento: [],
      bloqueada: [],
      concluida: [],
      cancelada: []
    };
    for (const t of tarefas) {
      if (mapa[t.status]) {
        mapa[t.status].push(t);
      }
    }
    return mapa;
  }, [tarefas]);

  const handleDragStart = (e: React.DragEvent, tarefaId: string) => {
    e.dataTransfer.setData('text/plain', tarefaId);
    e.dataTransfer.effectAllowed = 'move';
    setArrastandoId(tarefaId);
  };

  const handleDragEnd = () => {
    setArrastandoId(null);
    setColunaSobre(null);
  };

  const handleDragOver = (e: React.DragEvent, status: StatusTarefa) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    if (colunaSobre !== status) {
      setColunaSobre(status);
    }
  };

  const handleDrop = async (e: React.DragEvent, statusAlvo: StatusTarefa) => {
    e.preventDefault();
    setColunaSobre(null);
    const tarefaId = e.dataTransfer.getData('text/plain') || arrastandoId;
    if (!tarefaId) return;

    const tarefa = tarefas.find((t) => t.id === tarefaId);
    if (tarefa && tarefa.status !== statusAlvo) {
      await aoAlterarStatus(tarefaId, statusAlvo);
    }
    setArrastandoId(null);
  };

  return (
    <div
      className='grid grid-cols-1 gap-4 overflow-x-auto pb-4 md:grid-cols-3 lg:grid-cols-5'
      data-testid='kanban-board'
    >
      {COLUNAS_KANBAN.map((col) => {
        const itens = tarefasPorStatus[col.status];
        const estaSobre = colunaSobre === col.status;

        return (
          <div
            key={col.status}
            onDragOver={(e) => handleDragOver(e, col.status)}
            onDragLeave={() => setColunaSobre(null)}
            onDrop={(e) => handleDrop(e, col.status)}
            className={`flex flex-col min-h-[450px] rounded-xl border bg-muted/20 p-2.5 transition-all ${col.corBorda} ${
              estaSobre ? 'ring-2 ring-primary bg-primary/5' : ''
            }`}
            data-testid={`kanban-coluna-${col.status}`}
          >
            {/* Cabeçalho da Coluna */}
            <div className='flex items-center justify-between px-1.5 py-1 mb-2 border-b border-border/40'>
              <h3 className='text-xs font-semibold text-foreground'>{col.titulo}</h3>
              <Badge
                variant='outline'
                className={`h-5 px-1.5 text-[11px] font-bold ${col.corBadge}`}
              >
                {itens.length}
              </Badge>
            </div>

            {/* Lista de Cards da Coluna */}
            <div className='flex flex-col gap-2 flex-1'>
              {itens.length === 0 ? (
                <div className='flex flex-1 items-center justify-center rounded-lg border border-dashed border-border/40 p-4 text-center'>
                  <span className='text-[11px] text-muted-foreground'>Nenhuma tarefa</span>
                </div>
              ) : (
                itens.map((t) => {
                  const atrasada = isTarefaAtrasada(t.prazo_final, t.status);
                  const arrastando = arrastandoId === t.id;

                  return (
                    <Card
                      key={t.id}
                      draggable={!carregando}
                      onDragStart={(e) => handleDragStart(e, t.id)}
                      onDragEnd={handleDragEnd}
                      data-testid={`kanban-card-${t.id}`}
                      className={`cursor-grab active:cursor-grabbing p-3 transition-all hover:border-sidebar-ring/60 bg-card shadow-xs ${
                        arrastando ? 'opacity-40 scale-95 border-dashed border-primary' : ''
                      }`}
                    >
                      <div className='flex flex-col gap-2'>
                        {/* Topo do card: Grip, Projeto e Menu de Ações */}
                        <div className='flex items-start justify-between gap-1'>
                          <div className='flex items-center gap-1 text-[11px] text-muted-foreground min-w-0'>
                            <IconGripVertical className='size-3 text-muted-foreground/60 shrink-0' />
                            <IconFolder className='size-3 text-primary shrink-0' />
                            <span className='font-medium truncate max-w-[110px] text-foreground'>
                              {t.nome_projeto || (t.projeto_id ? 'Projeto' : 'Avulsa')}
                            </span>
                          </div>

                          <DropdownMenu>
                            <DropdownMenuTrigger
                              render={
                                <Button
                                  variant='ghost'
                                  size='sm'
                                  className='h-6 w-6 p-0 text-muted-foreground hover:text-foreground'
                                  aria-label={`Ações para a tarefa ${t.titulo}`}
                                >
                                  <IconDotsVertical className='size-3.5' />
                                </Button>
                              }
                            />
                            <DropdownMenuContent align='end' className='w-40 text-xs'>
                              <DropdownMenuItem onClick={() => aoEditar(t)}>
                                <IconEdit className='size-3.5 mr-2' />
                                <span>Editar</span>
                              </DropdownMenuItem>
                              {aoTransferir && (
                                <DropdownMenuItem onClick={() => aoTransferir(t)}>
                                  <IconArrowsExchange className='size-3.5 mr-2' />
                                  <span>Transferir</span>
                                </DropdownMenuItem>
                              )}
                              <DropdownMenuSub>
                                <DropdownMenuSubTrigger>
                                  <span>Mover status</span>
                                </DropdownMenuSubTrigger>
                                <DropdownMenuSubContent className='text-xs'>
                                  {COLUNAS_KANBAN.filter((c) => c.status !== t.status).map(
                                    (destino) => (
                                      <DropdownMenuItem
                                        key={destino.status}
                                        onClick={() => aoAlterarStatus(t.id, destino.status)}
                                      >
                                        <span>{destino.titulo}</span>
                                      </DropdownMenuItem>
                                    )
                                  )}
                                </DropdownMenuSubContent>
                              </DropdownMenuSub>
                              <DropdownMenuSeparator />
                              <DropdownMenuItem
                                onClick={() => aoExcluir(t)}
                                className='text-destructive focus:text-destructive'
                              >
                                <IconTrash className='size-3.5 mr-2' />
                                <span>Excluir</span>
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>

                        {/* Título & Descrição */}
                        <div className='space-y-0.5'>
                          <h4 className='text-xs font-semibold text-foreground line-clamp-2 leading-snug'>
                            {t.titulo}
                          </h4>
                          {t.descricao && (
                            <p className='text-[11px] text-muted-foreground line-clamp-2'>
                              {t.descricao}
                            </p>
                          )}
                        </div>

                        {/* Badges e Metadados do Card */}
                        <div className='flex flex-wrap items-center gap-1.5 pt-1 text-[10px]'>
                          <Badge
                            variant={VARIANTE_PRIORIDADE_TAREFA[t.prioridade]}
                            className='h-4 px-1 text-[9px] font-normal'
                          >
                            {ROTULO_PRIORIDADE_TAREFA[t.prioridade]}
                          </Badge>

                          {t.prazo_final && (
                            <span
                              className={`inline-flex items-center gap-0.5 ${
                                atrasada
                                  ? 'text-destructive font-semibold'
                                  : 'text-muted-foreground'
                              }`}
                            >
                              <IconCalendar className='size-3' />
                              <span>{formatarDataTarefa(t.prazo_final)}</span>
                            </span>
                          )}

                          {atrasada && (
                            <Badge
                              variant='destructive'
                              className='h-4 px-1 text-[8px] gap-0.5'
                              title='Prazo vencido'
                            >
                              <IconAlertTriangle className='size-2.5' />
                              Atrasada
                            </Badge>
                          )}

                          {t.estimativa_horas !== null && t.estimativa_horas !== undefined && (
                            <span className='ml-auto inline-flex items-center gap-0.5 text-muted-foreground font-mono'>
                              <IconClock className='size-3' />
                              <span>{formatarHorasTarefa(t.estimativa_horas)}</span>
                            </span>
                          )}
                        </div>
                      </div>
                    </Card>
                  );
                })
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
