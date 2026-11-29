'use client';

import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import type { PreferenciasRecursosProjeto } from '@/lib/api';

interface ConfiguracaoRecursosProps {
  recursos: PreferenciasRecursosProjeto;
  onChange: (recursos: PreferenciasRecursosProjeto) => void;
  disabled?: boolean;
}

interface ModuloInfo {
  chave: keyof PreferenciasRecursosProjeto;
  titulo: string;
  descricao: string;
}

const MODULOS: readonly ModuloInfo[] = [
  {
    chave: 'tarefas',
    titulo: 'Tarefas',
    descricao: 'Gestão de tarefas operacionais, listas de pendências e checklists de trabalho.'
  },
  {
    chave: 'epicos',
    titulo: 'Épicos',
    descricao: 'Agrupamento estratégico de entregas de longo prazo e metas macro.'
  },
  {
    chave: 'roadmap',
    titulo: 'Roadmap',
    descricao: 'Linha do tempo visual e planejamento de marcos com dependências.'
  },
  {
    chave: 'controle_horas',
    titulo: 'Controle de horas',
    descricao: 'Acompanhamento de horas trabalhadas, estimativas e apontamento de esforço.'
  },
  {
    chave: 'documentacao',
    titulo: 'Documentação',
    descricao: 'Base de conhecimento, notas técnicas, decisões e especificações centralizadas.'
  },
  {
    chave: 'controle_financeiro',
    titulo: 'Controle financeiro',
    descricao: 'Orçamento previsto, despesas alocadas e acompanhamento de saldo disponível.'
  },
  {
    chave: 'git_deploys',
    titulo: 'Git e Deploys',
    descricao: 'Integração com repositórios de código, branches, commits e esteiras de entrega.'
  },
  {
    chave: 'agentes_skills',
    titulo: 'Agentes e Skills',
    descricao: 'Assistentes autônomos e habilidades especializadas conectados ao fluxo do projeto.'
  },
  {
    chave: 'workflows_automacoes',
    titulo: 'Workflows e Automações',
    descricao: 'Rotinas automáticas, gatilhos de eventos e regras de transição customizadas.'
  }
];

export function ConfiguracaoRecursos({ recursos, onChange, disabled }: ConfiguracaoRecursosProps) {
  const handleToggle = (chave: keyof PreferenciasRecursosProjeto, checked: boolean) => {
    onChange({
      ...recursos,
      [chave]: checked
    });
  };

  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>
          Recursos Modulares Ativos por Padrão
        </h3>
        <p className='text-sm text-muted-foreground'>
          Escolha quais módulos virão habilitados por padrão ao criar um novo Projeto. Esta
          configuração é uma sugestão inicial e não modifica projetos existentes nem provisiona
          módulos futuros.
        </p>
      </div>

      <div className='divide-y divide-border rounded-lg border bg-card'>
        {MODULOS.map((modulo) => (
          <div
            key={modulo.chave}
            className='flex items-center justify-between p-4 transition-colors hover:bg-muted/40'
          >
            <div className='space-y-0.5 pr-4'>
              <Label
                htmlFor={`switch-${modulo.chave}`}
                className='text-sm font-medium text-foreground cursor-pointer'
              >
                {modulo.titulo}
              </Label>
              <p className='text-xs text-muted-foreground'>{modulo.descricao}</p>
            </div>
            <Switch
              id={`switch-${modulo.chave}`}
              checked={recursos[modulo.chave]}
              onCheckedChange={(checked) => handleToggle(modulo.chave, checked)}
              disabled={disabled}
              aria-label={`Ativar ${modulo.titulo} por padrão`}
            />
          </div>
        ))}
      </div>
    </div>
  );
}
