'use client';

import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import type { PoliticaVisibilidadeListagemDTO, StatusProjeto } from '@/lib/api';

interface ConfiguracaoVisibilidadeProps {
  visibilidade: PoliticaVisibilidadeListagemDTO;
  onChange: (visibilidade: PoliticaVisibilidadeListagemDTO) => void;
  disabled?: boolean;
}

interface StatusItem {
  id: StatusProjeto;
  label: string;
  descricao: string;
}

const TODOS_STATUS: readonly StatusItem[] = [
  {
    id: 'planejamento',
    label: 'Planejamento',
    descricao: 'Projetos em fase de concepção, especificação ou estimativas.'
  },
  {
    id: 'em_andamento',
    label: 'Em andamento',
    descricao: 'Projetos com execução ativa e tarefas em progresso.'
  },
  {
    id: 'pausado',
    label: 'Pausado',
    descricao: 'Projetos temporariamente suspensos aguardando retorno.'
  },
  {
    id: 'concluido',
    label: 'Concluído',
    descricao: 'Projetos finalizados e entregues com sucesso.'
  },
  {
    id: 'cancelado',
    label: 'Cancelado',
    descricao: 'Projetos descontinuados antes da entrega final.'
  },
  {
    id: 'arquivado',
    label: 'Arquivado',
    descricao: 'Projetos recolhidos do fluxo principal para histórico.'
  }
];

export function ConfiguracaoVisibilidade({
  visibilidade,
  onChange,
  disabled
}: ConfiguracaoVisibilidadeProps) {
  const selecionados = new Set(visibilidade.status_padrao);

  const handleToggle = (status: StatusProjeto, checked: boolean) => {
    let novos: StatusProjeto[];
    if (checked) {
      novos = Array.from(new Set([...visibilidade.status_padrao, status]));
    } else {
      // Pelo menos um deve permanecer selecionado
      if (visibilidade.status_padrao.length <= 1) {
        return;
      }
      novos = visibilidade.status_padrao.filter((s) => s !== status);
    }
    onChange({ status_padrao: novos });
  };

  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>Visibilidade Padrão na Listagem</h3>
        <p className='text-sm text-muted-foreground'>
          Escolha quais status de projetos devem ser exibidos inicialmente ao acessar a tela de
          Todos os Projetos. Filtros manuais aplicados na tela de listagem podem sobrescrever essas
          preferências temporariamente.
        </p>
      </div>

      <div className='divide-y divide-border rounded-lg border bg-card'>
        {TODOS_STATUS.map((item) => {
          const isChecked = selecionados.has(item.id);
          const isUnico = isChecked && visibilidade.status_padrao.length === 1;

          return (
            <div
              key={item.id}
              className='flex items-start space-x-3 p-4 transition-colors hover:bg-muted/40'
            >
              <Checkbox
                id={`check-status-${item.id}`}
                checked={isChecked}
                onCheckedChange={(checked) => handleToggle(item.id, Boolean(checked))}
                disabled={disabled || isUnico}
                className='mt-0.5'
                aria-label={`Exibir projetos com status ${item.label} por padrão`}
              />
              <div className='space-y-0.5'>
                <Label
                  htmlFor={`check-status-${item.id}`}
                  className='text-sm font-medium text-foreground cursor-pointer'
                >
                  {item.label}
                </Label>
                <p className='text-xs text-muted-foreground'>{item.descricao}</p>
                {isUnico && (
                  <p className='text-[11px] text-amber-500 font-medium'>
                    Pelo menos um status deve permanecer selecionado na visibilidade padrão.
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
