'use client';

import * as React from 'react';
import {
  IconAlertCircle,
  IconAlertTriangle,
  IconArrowsExchange,
  IconCalendar,
  IconChevronLeft,
  IconChevronRight,
  IconClock,
  IconDotsVertical,
  IconEdit,
  IconFolder,
  IconTrash
} from '@tabler/icons-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu';
import {
  COR_STATUS_TAREFA,
  formatarDataTarefa,
  formatarHorasTarefa,
  isTarefaAtrasada,
  ROTULO_PRIORIDADE_TAREFA,
  ROTULO_STATUS_TAREFA,
  VARIANTE_PRIORIDADE_TAREFA
} from '../tarefa-rules';
import type { StatusTarefa, TarefaDTO } from '../types';

interface TarefasTabelaCompactaProps {
  tarefas: TarefaDTO[];
  total: number;
  pagina: number;
  tamanhoPagina: number;
  paginas: number;
  aoMudarPagina: (novaPagina: number) => void;
  aoAlterarStatus: (tarefaId: string, novoStatus: StatusTarefa) => Promise<void>;
  aoEditar: (tarefa: TarefaDTO) => void;
  aoTransferir?: (tarefa: TarefaDTO) => void;
  aoExcluir: (tarefa: TarefaDTO) => void;
  carregando?: boolean;
}

export function TarefasTabelaCompacta({
  tarefas,
  pagina,
  paginas,
  aoMudarPagina,
  aoAlterarStatus,
  aoEditar,
  aoTransferir,
  aoExcluir,
  carregando
}: TarefasTabelaCompactaProps) {
  if (tarefas.length === 0) {
    return (
      <Card className='flex flex-col items-center justify-center p-8 text-center border-dashed bg-card/20'>
        <IconAlertCircle className='size-8 text-muted-foreground mb-2' />
        <h3 className='text-sm font-semibold text-foreground'>Nenhuma tarefa encontrada</h3>
        <p className='text-xs text-muted-foreground mt-1 max-w-sm'>
          Nenhuma tarefa corresponde aos filtros selecionados ou ainda não há tarefas cadastradas.
        </p>
      </Card>
    );
  }

  return (
    <div className='flex flex-col gap-3'>
      {/* Tabela / Lista Compacta */}
      <div className='overflow-x-auto rounded-xl border border-border/60 bg-card/30'>
        <table className='w-full text-left text-xs'>
          <thead className='border-b border-border/60 bg-muted/30 text-muted-foreground font-medium'>
            <tr>
              <th className='py-2.5 px-3'>Título</th>
              <th className='py-2.5 px-3'>Projeto</th>
              <th className='py-2.5 px-3'>Status</th>
              <th className='py-2.5 px-3'>Prioridade</th>
              <th className='py-2.5 px-3'>Prazo</th>
              <th className='py-2.5 px-3'>Estimativa</th>
              <th className='py-2.5 px-3 text-right'>Ações</th>
            </tr>
          </thead>
          <tbody className='divide-y divide-border/40'>
            {tarefas.map((t) => {
              const atrasada = isTarefaAtrasada(t.prazo_final, t.status);
              return (
                <tr
                  key={t.id}
                  className='hover:bg-muted/20 transition-colors'
                  data-testid={`tarefa-row-${t.id}`}
                >
                  {/* Título & Descrição resumida */}
                  <td className='py-3 px-3 max-w-[280px]'>
                    <div className='flex flex-col gap-0.5'>
                      <span className='font-medium text-foreground line-clamp-1'>{t.titulo}</span>
                      {t.descricao && (
                        <span className='text-[11px] text-muted-foreground line-clamp-1'>
                          {t.descricao}
                        </span>
                      )}
                    </div>
                  </td>

                  {/* Projeto Vinculado */}
                  <td className='py-3 px-3 whitespace-nowrap'>
                    <div className='flex items-center gap-1.5 text-muted-foreground'>
                      <IconFolder className='size-3.5 text-primary shrink-0' />
                      <span className='font-medium text-foreground truncate max-w-[150px]'>
                        {t.nome_projeto || (t.projeto_id ? 'Projeto' : 'Avulsa')}
                      </span>
                    </div>
                  </td>

                  {/* Status Inline com Dropdown */}
                  <td className='py-3 px-3 whitespace-nowrap'>
                    <select
                      value={t.status}
                      disabled={carregando}
                      onChange={(e) => aoAlterarStatus(t.id, e.target.value as StatusTarefa)}
                      aria-label={`Alterar status da tarefa ${t.titulo}`}
                      className={`h-7 rounded-md border px-2 py-0.5 text-xs font-medium cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring ${COR_STATUS_TAREFA[t.status]}`}
                    >
                      {(Object.keys(ROTULO_STATUS_TAREFA) as StatusTarefa[]).map((s) => (
                        <option key={s} value={s} className='bg-popover text-popover-foreground'>
                          {ROTULO_STATUS_TAREFA[s]}
                        </option>
                      ))}
                    </select>
                  </td>

                  {/* Prioridade */}
                  <td className='py-3 px-3 whitespace-nowrap'>
                    <Badge
                      variant={VARIANTE_PRIORIDADE_TAREFA[t.prioridade]}
                      className='text-[10px] font-normal'
                    >
                      {ROTULO_PRIORIDADE_TAREFA[t.prioridade]}
                    </Badge>
                  </td>

                  {/* Prazo */}
                  <td className='py-3 px-3 whitespace-nowrap'>
                    <div className='flex items-center gap-1.5'>
                      <IconCalendar className='size-3.5 text-muted-foreground shrink-0' />
                      <span
                        className={
                          atrasada ? 'text-destructive font-medium' : 'text-muted-foreground'
                        }
                      >
                        {formatarDataTarefa(t.prazo_final)}
                      </span>
                      {atrasada && (
                        <Badge
                          variant='destructive'
                          className='h-4 px-1 text-[9px] gap-0.5'
                          title='Tarefa atrasada'
                        >
                          <IconAlertTriangle className='size-2.5' />
                          Atrasada
                        </Badge>
                      )}
                    </div>
                  </td>

                  {/* Estimativa de Horas */}
                  <td className='py-3 px-3 whitespace-nowrap text-muted-foreground'>
                    <div className='flex items-center gap-1'>
                      <IconClock className='size-3.5 text-muted-foreground shrink-0' />
                      <span>{formatarHorasTarefa(t.estimativa_horas)}</span>
                    </div>
                  </td>

                  {/* Ações */}
                  <td className='py-3 px-3 whitespace-nowrap text-right'>
                    <DropdownMenu>
                      <DropdownMenuTrigger
                        render={
                          <Button
                            variant='ghost'
                            size='sm'
                            className='h-7 w-7 p-0'
                            aria-label={`Ações para a tarefa ${t.titulo}`}
                          >
                            <IconDotsVertical className='size-3.5' />
                          </Button>
                        }
                      />
                      <DropdownMenuContent align='end' className='w-36 text-xs'>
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
                        <DropdownMenuItem
                          onClick={() => aoExcluir(t)}
                          className='text-destructive focus:text-destructive'
                        >
                          <IconTrash className='size-3.5 mr-2' />
                          <span>Excluir</span>
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Controles de Paginação */}
      {paginas > 1 && (
        <div className='flex items-center justify-between border-t border-border/40 pt-3 text-xs text-muted-foreground'>
          <span>
            Página <strong className='text-foreground'>{pagina}</strong> de{' '}
            <strong className='text-foreground'>{paginas}</strong>
          </span>

          <div className='flex items-center gap-1.5'>
            <Button
              variant='outline'
              size='sm'
              onClick={() => aoMudarPagina(Math.max(1, pagina - 1))}
              disabled={pagina <= 1 || carregando}
              className='h-8 px-2.5 gap-1'
              aria-label='Ir para página anterior'
            >
              <IconChevronLeft className='size-3.5' />
              <span className='hidden sm:inline'>Anterior</span>
            </Button>

            <Button
              variant='outline'
              size='sm'
              onClick={() => aoMudarPagina(Math.min(paginas, pagina + 1))}
              disabled={pagina >= paginas || carregando}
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
