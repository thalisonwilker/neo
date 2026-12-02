import type {
  CicloVidaProjeto,
  CriarProjetoPayload,
  MetodologiaProjeto,
  PreferenciasRecursosProjeto,
  PrioridadeProjeto,
  StatusProjeto,
  TipoProjeto
} from '@/lib/api';

export const MAX_NOME_PROJETO = 100;
export const MAX_DESCRICAO_PROJETO = 2000;
export const MAX_OBJETIVO_PROJETO = 1000;
export const MAX_META_SEMANAL_PROJETO = 168;

export type EtapaWizardProjeto = 1 | 2 | 3 | 4;

export const ETAPAS_CADASTRO_PROJETO: readonly {
  etapa: EtapaWizardProjeto;
  codigo: string;
  titulo: string;
  resumo: string;
}[] = [
  { etapa: 1, codigo: '01', titulo: 'Identificação', resumo: 'Nome, propósito e tipo' },
  { etapa: 2, codigo: '02', titulo: 'Planejamento', resumo: 'Ciclo de vida, prioridade e horas' },
  { etapa: 3, codigo: '03', titulo: 'Recursos', resumo: 'Preferências modulares' },
  { etapa: 4, codigo: '04', titulo: 'Revisão', resumo: 'Conferência e criação' }
];

export const TIPOS_DE_PROJETO: readonly {
  valor: TipoProjeto;
  rotulo: string;
  descricao: string;
}[] = [
  {
    valor: 'desenvolvimento_software',
    rotulo: 'Desenvolvimento de Software',
    descricao: 'SaaS, APIs, aplicativos, sistemas e evolução contínua de produto.'
  },
  {
    valor: 'comercial',
    rotulo: 'Comercial',
    descricao: 'Prospecção, propostas, expansão de receita e entregas comerciais.'
  },
  {
    valor: 'operacional',
    rotulo: 'Operacional',
    descricao: 'Processos internos, infraestrutura, suporte e eficiência contínua.'
  },
  {
    valor: 'pesquisa',
    rotulo: 'Pesquisa',
    descricao: 'Descoberta técnica, provas de conceito e estudos exploratórios.'
  },
  {
    valor: 'marketing',
    rotulo: 'Marketing',
    descricao: 'Campanhas, conteúdo, posicionamento e aquisição.'
  },
  {
    valor: 'personalizado',
    rotulo: 'Personalizado',
    descricao: 'Estrutura livre para qualquer outra iniciativa de trabalho.'
  }
];

export const CICLOS_DE_VIDA_PROJETO: readonly {
  valor: CicloVidaProjeto;
  rotulo: string;
  descricao: string;
}[] = [
  {
    valor: 'prazo_definido',
    rotulo: 'Prazo definido',
    descricao: 'Iniciativa com janela de entrega, data de início e prazo final opcional.'
  },
  {
    valor: 'evolucao_continua',
    rotulo: 'Evolução contínua',
    descricao: 'Produto ou sistema vivo (SaaS, ERP, open source), sem prazo de encerramento.'
  }
];

export const PRIORIDADES_PROJETO: readonly {
  valor: PrioridadeProjeto;
  rotulo: string;
}[] = [
  { valor: 'baixa', rotulo: 'Baixa' },
  { valor: 'normal', rotulo: 'Normal' },
  { valor: 'alta', rotulo: 'Alta' },
  { valor: 'urgente', rotulo: 'Urgente' }
];

export const METODOLOGIAS_PROJETO: readonly {
  valor: MetodologiaProjeto;
  rotulo: string;
}[] = [
  { valor: 'kanban', rotulo: 'Kanban' },
  { valor: 'scrum', rotulo: 'Scrum' },
  { valor: 'lista_tarefas', rotulo: 'Lista de tarefas' },
  { valor: 'personalizada', rotulo: 'Personalizada' }
];

export interface DefinicaoRecursoProjeto {
  chave: keyof PreferenciasRecursosProjeto;
  rotulo: string;
  descricao: string;
  padrao: boolean;
  futura: boolean;
}

export const RECURSOS_DE_PROJETO: readonly DefinicaoRecursoProjeto[] = [
  {
    chave: 'tarefas',
    rotulo: 'Tarefas',
    descricao: 'Backlog operacional, execução diária e acompanhamento.',
    padrao: true,
    futura: false
  },
  {
    chave: 'epicos',
    rotulo: 'Épicos',
    descricao: 'Agrupamento de entregas maiores e objetivos trimestrais.',
    padrao: true,
    futura: true
  },
  {
    chave: 'roadmap',
    rotulo: 'Roadmap',
    descricao: 'Visão de marcos e sequência de evolução do projeto.',
    padrao: true,
    futura: true
  },
  {
    chave: 'controle_horas',
    rotulo: 'Controle de horas',
    descricao: 'Apontamento futuro e acompanhamento de estimativa e meta.',
    padrao: true,
    futura: true
  },
  {
    chave: 'documentacao',
    rotulo: 'Documentação',
    descricao: 'Especificações, decisões técnicas e base de conhecimento.',
    padrao: true,
    futura: true
  },
  {
    chave: 'controle_financeiro',
    rotulo: 'Controle financeiro',
    descricao: 'Orçamentos, receitas e custos associados ao projeto.',
    padrao: false,
    futura: true
  },
  {
    chave: 'git_deploys',
    rotulo: 'Git e Deploys',
    descricao: 'Preferência para futura vinculação de repositórios em Entregas → Git.',
    padrao: false,
    futura: true
  },
  {
    chave: 'agentes_skills',
    rotulo: 'Agentes e Skills',
    descricao: 'Apoio futuro de agentes especializados para este projeto.',
    padrao: false,
    futura: true
  },
  {
    chave: 'workflows_automacoes',
    rotulo: 'Workflows e Automações',
    descricao: 'Rotinas automatizadas entre etapas do projeto.',
    padrao: false,
    futura: true
  }
];

export const CONFIGURACAO_INICIAL_PROJETO: PreferenciasRecursosProjeto = {
  tarefas: true,
  epicos: true,
  roadmap: true,
  controle_horas: true,
  documentacao: true,
  controle_financeiro: false,
  git_deploys: false,
  agentes_skills: false,
  workflows_automacoes: false
};

export interface EstadoWizardProjeto {
  nome: string;
  descricao: string;
  objetivo: string;
  tipo: TipoProjeto;
  ciclo_vida: CicloVidaProjeto;
  cicloVidaEditadoManualmente: boolean;
  prioridade: PrioridadeProjeto;
  metodologia: MetodologiaProjeto;
  data_inicio: string;
  prazo_final: string;
  estimativa_horas: string;
  meta_semanal_horas: string;
  configuracao: PreferenciasRecursosProjeto;
}

export function cicloVidaSugeridoParaTipo(tipo: TipoProjeto): CicloVidaProjeto {
  return tipo === 'desenvolvimento_software' ? 'evolucao_continua' : 'prazo_definido';
}

export function criarEstadoInicialWizard(defaults?: {
  padroes?: Partial<{
    tipo: TipoProjeto;
    ciclo_vida: CicloVidaProjeto;
    metodologia: MetodologiaProjeto;
    prioridade: PrioridadeProjeto;
  }>;
  recursos?: Partial<PreferenciasRecursosProjeto>;
}): EstadoWizardProjeto {
  const tipo = defaults?.padroes?.tipo ?? 'desenvolvimento_software';
  const cicloVida = defaults?.padroes?.ciclo_vida ?? cicloVidaSugeridoParaTipo(tipo);
  return {
    nome: '',
    descricao: '',
    objetivo: '',
    tipo,
    ciclo_vida: cicloVida,
    cicloVidaEditadoManualmente: Boolean(defaults?.padroes?.ciclo_vida),
    prioridade: defaults?.padroes?.prioridade ?? 'normal',
    metodologia: defaults?.padroes?.metodologia ?? 'kanban',
    data_inicio: '',
    prazo_final: '',
    estimativa_horas: '',
    meta_semanal_horas: '',
    configuracao: {
      ...CONFIGURACAO_INICIAL_PROJETO,
      ...defaults?.recursos
    }
  };
}

export function aplicarMudancaDeTipo(
  estado: EstadoWizardProjeto,
  novoTipo: TipoProjeto
): EstadoWizardProjeto {
  if (estado.cicloVidaEditadoManualmente) {
    return { ...estado, tipo: novoTipo };
  }
  return {
    ...estado,
    tipo: novoTipo,
    ciclo_vida: cicloVidaSugeridoParaTipo(novoTipo)
  };
}

export type ErrosWizardProjeto = Partial<
  Record<
    | 'nome'
    | 'descricao'
    | 'objetivo'
    | 'data_inicio'
    | 'prazo_final'
    | 'estimativa_horas'
    | 'meta_semanal_horas',
    string
  >
>;

function parseNumeroOpcional(bruto: string): number | null | 'invalido' {
  const limpo = bruto.trim();
  if (!limpo) return null;
  const normalizado = limpo.replace(',', '.');
  if (!/^-?\d+(\.\d+)?$/.test(normalizado)) return 'invalido';
  const num = Number(normalizado);
  return Number.isFinite(num) ? Math.round(num * 100) / 100 : 'invalido';
}

export function validarEtapaWizard(
  etapa: EtapaWizardProjeto,
  estado: EstadoWizardProjeto
): ErrosWizardProjeto {
  const erros: ErrosWizardProjeto = {};

  if (etapa === 1 || etapa === 4) {
    const nomeLimpo = estado.nome.trim();
    if (!nomeLimpo) {
      erros.nome = 'Informe o nome do projeto.';
    } else if (nomeLimpo.length > MAX_NOME_PROJETO) {
      erros.nome = `O nome deve ter no máximo ${MAX_NOME_PROJETO} caracteres.`;
    }

    if (estado.descricao.trim().length > MAX_DESCRICAO_PROJETO) {
      erros.descricao = `A descrição deve ter no máximo ${MAX_DESCRICAO_PROJETO} caracteres.`;
    }
    if (estado.objetivo.trim().length > MAX_OBJETIVO_PROJETO) {
      erros.objetivo = `O objetivo deve ter no máximo ${MAX_OBJETIVO_PROJETO} caracteres.`;
    }
  }

  if (etapa === 2 || etapa === 4) {
    const inicio = estado.data_inicio.trim();
    const prazo = estado.prazo_final.trim();
    if (estado.ciclo_vida === 'prazo_definido' && inicio && prazo && prazo < inicio) {
      erros.prazo_final = 'O prazo final não pode ser anterior à data de início.';
    }

    const estimativa = parseNumeroOpcional(estado.estimativa_horas);
    if (estimativa === 'invalido' || (estimativa !== null && estimativa < 0)) {
      erros.estimativa_horas = 'Informe um número válido igual ou maior que 0.';
    }

    if (estado.ciclo_vida === 'evolucao_continua') {
      const meta = parseNumeroOpcional(estado.meta_semanal_horas);
      if (meta === 'invalido' || (meta !== null && (meta < 0 || meta > MAX_META_SEMANAL_PROJETO))) {
        erros.meta_semanal_horas = 'A meta semanal deve estar entre 0 e 168 horas.';
      }
    }
  }

  return erros;
}

export function montarPayloadCriarProjeto(estado: EstadoWizardProjeto): CriarProjetoPayload {
  const estimativa = parseNumeroOpcional(estado.estimativa_horas);
  const metaSemanal = parseNumeroOpcional(estado.meta_semanal_horas);
  const descricao = estado.descricao.trim();
  const objetivo = estado.objetivo.trim();
  const dataInicio = estado.data_inicio.trim();
  const prazoFinal = estado.prazo_final.trim();

  return {
    nome: estado.nome.trim(),
    descricao: descricao.length > 0 ? descricao : null,
    objetivo: objetivo.length > 0 ? objetivo : null,
    tipo: estado.tipo,
    ciclo_vida: estado.ciclo_vida,
    prioridade: estado.prioridade,
    metodologia: estado.metodologia,
    data_inicio: dataInicio.length > 0 ? dataInicio : null,
    prazo_final:
      estado.ciclo_vida === 'prazo_definido' && prazoFinal.length > 0 ? prazoFinal : null,
    estimativa_horas: typeof estimativa === 'number' ? estimativa : null,
    meta_semanal_horas:
      estado.ciclo_vida === 'evolucao_continua' && typeof metaSemanal === 'number'
        ? metaSemanal
        : null,
    configuracao: { ...estado.configuracao }
  };
}

export function assinaturaPayloadProjeto(payload: CriarProjetoPayload): string {
  return JSON.stringify(payload);
}

export function wizardFoiAlterado(estado: EstadoWizardProjeto): boolean {
  const inicial = criarEstadoInicialWizard();
  return (
    estado.nome.trim() !== inicial.nome ||
    estado.descricao.trim() !== inicial.descricao ||
    estado.objetivo.trim() !== inicial.objetivo ||
    estado.tipo !== inicial.tipo ||
    estado.ciclo_vida !== inicial.ciclo_vida ||
    estado.prioridade !== inicial.prioridade ||
    estado.metodologia !== inicial.metodologia ||
    estado.data_inicio !== inicial.data_inicio ||
    estado.prazo_final !== inicial.prazo_final ||
    estado.estimativa_horas !== inicial.estimativa_horas ||
    estado.meta_semanal_horas !== inicial.meta_semanal_horas ||
    JSON.stringify(estado.configuracao) !== JSON.stringify(inicial.configuracao)
  );
}

export const ROTULO_TIPO_PROJETO: Record<TipoProjeto, string> = {
  desenvolvimento_software: 'Desenvolvimento de Software',
  comercial: 'Comercial',
  operacional: 'Operacional',
  pesquisa: 'Pesquisa',
  marketing: 'Marketing',
  personalizado: 'Personalizado'
};

export const ROTULO_CICLO_VIDA: Record<CicloVidaProjeto, string> = {
  prazo_definido: 'Prazo definido',
  evolucao_continua: 'Evolução contínua'
};

export const ROTULO_STATUS_PROJETO: Record<StatusProjeto, string> = {
  planejamento: 'Planejamento',
  em_andamento: 'Em andamento',
  pausado: 'Pausado',
  concluido: 'Concluído',
  cancelado: 'Cancelado',
  arquivado: 'Arquivado'
};

export const ROTULO_PRIORIDADE_PROJETO: Record<PrioridadeProjeto, string> = {
  baixa: 'Baixa',
  normal: 'Normal',
  alta: 'Alta',
  urgente: 'Urgente'
};

export const ROTULO_METODOLOGIA_PROJETO: Record<MetodologiaProjeto, string> = {
  kanban: 'Kanban',
  scrum: 'Scrum',
  lista_tarefas: 'Lista de tarefas',
  personalizada: 'Personalizada'
};

export function formatarDataProjeto(iso: string | null): string {
  if (!iso) return 'Não informada';
  const partes = iso.split('-');
  if (partes.length !== 3) return iso;
  return `${partes[2]}/${partes[1]}/${partes[0]}`;
}

export function formatarHorasProjeto(valor: number | null): string {
  if (valor === null || valor === undefined) return 'Não informada';
  const texto = Number.isInteger(valor) ? String(valor) : String(valor).replace('.', ',');
  return `${texto}h`;
}

export function formatarPrazoFinalProjeto(
  prazoFinal: string | null,
  cicloVida: CicloVidaProjeto
): string {
  if (cicloVida === 'evolucao_continua' || !prazoFinal) {
    return 'Sem prazo definido';
  }
  return formatarDataProjeto(prazoFinal);
}

export function isProjetoAtivo(status: StatusProjeto): boolean {
  return status === 'planejamento' || status === 'em_andamento' || status === 'pausado';
}

export const VARIANTE_STATUS_PROJETO: Record<
  StatusProjeto,
  'default' | 'secondary' | 'outline' | 'destructive'
> = {
  planejamento: 'secondary',
  em_andamento: 'default',
  pausado: 'outline',
  concluido: 'secondary',
  cancelado: 'destructive',
  arquivado: 'outline'
};

export const OPCOES_FILTRO_STATUS = [
  { valor: 'todos', rotulo: 'Todos os status' },
  { valor: 'planejamento', rotulo: 'Planejamento' },
  { valor: 'em_andamento', rotulo: 'Em andamento' },
  { valor: 'pausado', rotulo: 'Pausado' },
  { valor: 'concluido', rotulo: 'Concluído' },
  { valor: 'cancelado', rotulo: 'Cancelado' },
  { valor: 'arquivado', rotulo: 'Arquivado' }
] as const;

export const OPCOES_ORDENACAO_PROJETO = [
  { valor: 'atualizado_em', rotulo: 'Última atualização' },
  { valor: 'criado_em', rotulo: 'Data de criação' },
  { valor: 'nome', rotulo: 'Nome' }
] as const;
