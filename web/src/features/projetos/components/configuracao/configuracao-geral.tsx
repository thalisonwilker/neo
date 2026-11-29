'use client';

import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import type {
  CicloVidaProjeto,
  MetodologiaProjeto,
  PadroesNovosProjetosDTO,
  PrioridadeProjeto,
  TipoProjeto
} from '@/lib/api';

interface ConfiguracaoGeralProps {
  padroes: PadroesNovosProjetosDTO;
  onChange: (padroes: PadroesNovosProjetosDTO) => void;
  disabled?: boolean;
}

export function ConfiguracaoGeral({ padroes, onChange, disabled }: ConfiguracaoGeralProps) {
  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>Padrões de Novos Projetos</h3>
        <p className='text-sm text-muted-foreground'>
          Defina as preferências que virão pré-selecionadas ao cadastrar novos Projetos neste
          Espaço. Essas escolhas podem ser alteradas a qualquer momento pelo usuário durante o
          cadastro.
        </p>
      </div>

      <div className='grid grid-cols-1 gap-6 sm:grid-cols-2'>
        <div className='space-y-2'>
          <Label htmlFor='padrao-tipo'>Tipo de Projeto Padrão</Label>
          <Select
            value={padroes.tipo}
            onValueChange={(val) => onChange({ ...padroes, tipo: val as TipoProjeto })}
            disabled={disabled}
          >
            <SelectTrigger id='padrao-tipo'>
              <SelectValue placeholder='Selecione o tipo padrão' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='desenvolvimento_software'>Desenvolvimento de Software</SelectItem>
              <SelectItem value='comercial'>Comercial</SelectItem>
              <SelectItem value='operacional'>Operacional</SelectItem>
              <SelectItem value='pesquisa'>Pesquisa</SelectItem>
              <SelectItem value='marketing'>Marketing</SelectItem>
              <SelectItem value='personalizado'>Personalizado</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className='space-y-2'>
          <Label htmlFor='padrao-ciclo'>Ciclo de Vida Padrão</Label>
          <Select
            value={padroes.ciclo_vida}
            onValueChange={(val) => onChange({ ...padroes, ciclo_vida: val as CicloVidaProjeto })}
            disabled={disabled}
          >
            <SelectTrigger id='padrao-ciclo'>
              <SelectValue placeholder='Selecione o ciclo de vida' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='evolucao_continua'>Evolução Contínua</SelectItem>
              <SelectItem value='prazo_definido'>Prazo Definido</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className='space-y-2'>
          <Label htmlFor='padrao-metodologia'>Metodologia Padrão</Label>
          <Select
            value={padroes.metodologia}
            onValueChange={(val) =>
              onChange({ ...padroes, metodologia: val as MetodologiaProjeto })
            }
            disabled={disabled}
          >
            <SelectTrigger id='padrao-metodologia'>
              <SelectValue placeholder='Selecione a metodologia' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='kanban'>Kanban</SelectItem>
              <SelectItem value='scrum'>Scrum</SelectItem>
              <SelectItem value='lista_tarefas'>Lista de Tarefas</SelectItem>
              <SelectItem value='personalizada'>Personalizada</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className='space-y-2'>
          <Label htmlFor='padrao-prioridade'>Prioridade Padrão</Label>
          <Select
            value={padroes.prioridade}
            onValueChange={(val) => onChange({ ...padroes, prioridade: val as PrioridadeProjeto })}
            disabled={disabled}
          >
            <SelectTrigger id='padrao-prioridade'>
              <SelectValue placeholder='Selecione a prioridade' />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value='baixa'>Baixa</SelectItem>
              <SelectItem value='normal'>Normal</SelectItem>
              <SelectItem value='alta'>Alta</SelectItem>
              <SelectItem value='urgente'>Urgente</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  );
}
