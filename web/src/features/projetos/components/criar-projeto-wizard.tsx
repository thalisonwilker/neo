'use client';

import { useAuth } from '@/features/auth/session';
import { IconAlertCircle, IconArrowLeft, IconArrowRight, IconCheck } from '@tabler/icons-react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useId, useRef, useState } from 'react';
import { toast } from 'sonner';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle
} from '@/components/ui/alert-dialog';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { LoadingButton } from '@/components/ui/loading-button';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { Separator } from '@/components/ui/separator';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { IconeDoTipoEspaco } from '@/features/espacos/components/icone-do-tipo';
import { espacoSuportaProjetos, PERFIS_DE_TIPO, rotaDoEspaco } from '@/features/espacos/perfis';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import {
  criarProjeto,
  fetchConfiguracaoProjetosEspaco,
  type CicloVidaProjeto,
  type ConfiguracaoModuloProjetosDTO,
  type EspacoDTO,
  type MetodologiaProjeto,
  type PrioridadeProjeto,
  type TipoProjeto
} from '@/lib/api';
import { cn } from '@/lib/utils';
import {
  aplicarMudancaDeTipo,
  assinaturaPayloadProjeto,
  CICLOS_DE_VIDA_PROJETO,
  criarEstadoInicialWizard,
  ETAPAS_CADASTRO_PROJETO,
  formatarDataProjeto,
  formatarHorasProjeto,
  MAX_DESCRICAO_PROJETO,
  MAX_NOME_PROJETO,
  MAX_OBJETIVO_PROJETO,
  METODOLOGIAS_PROJETO,
  montarPayloadCriarProjeto,
  PRIORIDADES_PROJETO,
  RECURSOS_DE_PROJETO,
  ROTULO_CICLO_VIDA,
  ROTULO_METODOLOGIA_PROJETO,
  ROTULO_PRIORIDADE_PROJETO,
  ROTULO_TIPO_PROJETO,
  TIPOS_DE_PROJETO,
  validarEtapaWizard,
  wizardFoiAlterado,
  type ErrosWizardProjeto,
  type EstadoWizardProjeto,
  type EtapaWizardProjeto
} from '../projeto-rules';

export function TipoEspacoNaoSuportado({ espaco }: { espaco: EspacoDTO }) {
  return (
    <div className='mx-auto flex max-w-xl flex-1 flex-col justify-center p-6'>
      <Card>
        <CardHeader>
          <CardTitle>Projetos disponíveis apenas em Espaços de Trabalho e Pessoal</CardTitle>
          <CardDescription>
            O Espaço <strong>{espaco.nome}</strong> é do tipo {PERFIS_DE_TIPO[espaco.tipo].rotulo} e
            usa tarefas avulsas, sem Projetos.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            href={rotaDoEspaco(espaco.id)}
            className='text-primary inline-flex items-center gap-1.5 text-sm underline underline-offset-4'
          >
            <IconArrowLeft className='size-4' aria-hidden />
            Voltar ao Espaço
          </Link>
        </CardContent>
      </Card>
    </div>
  );
}

function StepperCadastroProjeto({
  etapaAtual,
  maiorEtapaAlcancada,
  aoSelecionar
}: {
  etapaAtual: EtapaWizardProjeto;
  maiorEtapaAlcancada: EtapaWizardProjeto;
  aoSelecionar: (etapa: EtapaWizardProjeto) => void;
}) {
  return (
    <nav aria-label='Etapas do cadastro'>
      <ol className='grid grid-cols-2 gap-2 md:grid-cols-4'>
        {ETAPAS_CADASTRO_PROJETO.map((item) => {
          const ativa = item.etapa === etapaAtual;
          const concluida = item.etapa < etapaAtual;
          const acessivel = item.etapa <= maiorEtapaAlcancada;
          return (
            <li key={item.etapa}>
              <button
                type='button'
                disabled={!acessivel}
                aria-current={ativa ? 'step' : undefined}
                onClick={() => aoSelecionar(item.etapa)}
                className={cn(
                  'flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left transition-colors',
                  ativa && 'border-primary bg-primary/10 text-foreground',
                  !ativa && concluida && 'border-primary/40 bg-card/70 text-foreground',
                  !ativa && !concluida && 'border-border/60 bg-card/30 text-muted-foreground',
                  acessivel
                    ? 'cursor-pointer hover:border-primary/60'
                    : 'cursor-not-allowed opacity-60'
                )}
              >
                <span
                  aria-hidden
                  className={cn(
                    'flex size-7 shrink-0 items-center justify-center rounded-full border text-xs font-semibold',
                    ativa && 'border-primary bg-primary text-primary-foreground',
                    concluida && 'border-primary/60 bg-primary/20 text-primary',
                    !ativa && !concluida && 'border-border text-muted-foreground'
                  )}
                >
                  {concluida ? <IconCheck className='size-3.5' /> : item.codigo}
                </span>
                <span className='min-w-0'>
                  <span className='block truncate text-sm font-medium'>{item.titulo}</span>
                  <span className='text-muted-foreground hidden truncate text-xs sm:block'>
                    {item.resumo}
                  </span>
                </span>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

function FormularioNovoProjeto({
  espaco,
  configuracao
}: {
  espaco: EspacoDTO;
  configuracao?: ConfiguracaoModuloProjetosDTO | null;
}) {
  const { getToken } = useAuth();
  const router = useRouter();
  const contextoNeo = useUsuarioNeo();
  const formId = useId();

  const [etapa, setEtapa] = useState<EtapaWizardProjeto>(1);
  const [maiorEtapa, setMaiorEtapa] = useState<EtapaWizardProjeto>(1);
  const [estado, setEstado] = useState<EstadoWizardProjeto>(() =>
    criarEstadoInicialWizard({
      padroes: configuracao?.padroes,
      recursos: configuracao?.recursos_padrao
    })
  );
  const [erros, setErros] = useState<ErrosWizardProjeto>({});
  const [erroApi, setErroApi] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [confirmarSaida, setConfirmarSaida] = useState(false);

  const emEnvioRef = useRef(false);
  const concluidoRef = useRef(false);
  const idempotencyRef = useRef<{ assinatura: string; chave: string } | null>(null);

  const alterado = wizardFoiAlterado(estado);

  useEffect(() => {
    if (!alterado || concluidoRef.current) return;
    const aoDescarregar = (event: BeforeUnloadEvent) => {
      event.preventDefault();
    };
    window.addEventListener('beforeunload', aoDescarregar);
    return () => window.removeEventListener('beforeunload', aoDescarregar);
  }, [alterado]);

  function atualizarCampo<K extends keyof EstadoWizardProjeto>(
    campo: K,
    valor: EstadoWizardProjeto[K]
  ) {
    setEstado((atual) => ({ ...atual, [campo]: valor }));
    if (campo in erros) {
      setErros((atual) => ({ ...atual, [campo]: undefined }));
    }
    if (erroApi) setErroApi(null);
  }

  function irParaEtapa(destino: EtapaWizardProjeto) {
    if (destino <= etapa) {
      setErros({});
      setEtapa(destino);
      return;
    }
    const validacao = validarEtapaWizard(etapa, estado);
    if (Object.keys(validacao).length > 0) {
      setErros(validacao);
      return;
    }
    setErros({});
    setEtapa(destino);
    setMaiorEtapa((atual) => (destino > atual ? destino : atual));
  }

  function tentarCancelar() {
    if (alterado) {
      setConfirmarSaida(true);
      return;
    }
    router.push(rotaDoEspaco(espaco.id));
  }

  async function enviarCriacao() {
    if (emEnvioRef.current) return;
    const validacao = validarEtapaWizard(4, estado);
    if (Object.keys(validacao).length > 0) {
      setErros(validacao);
      setEtapa(validacao.nome || validacao.descricao || validacao.objetivo ? 1 : 2);
      return;
    }

    const payload = montarPayloadCriarProjeto(estado);
    const assinatura = assinaturaPayloadProjeto(payload);
    if (!idempotencyRef.current || idempotencyRef.current.assinatura !== assinatura) {
      idempotencyRef.current = { assinatura, chave: crypto.randomUUID() };
    }

    emEnvioRef.current = true;
    setEnviando(true);
    setErroApi(null);

    try {
      const token = await getToken();
      const resultado = await criarProjeto(token, espaco.id, payload, idempotencyRef.current.chave);
      if (resultado.ok) {
        concluidoRef.current = true;
        idempotencyRef.current = null;
        toast.success('Projeto criado com sucesso.');
        contextoNeo?.recarregar();
        router.push(`${rotaDoEspaco(espaco.id)}/projetos/${resultado.projeto.id}`);
        return;
      }

      if (resultado.status === 409 && resultado.erro.erro === 'idempotencia_conflitante') {
        idempotencyRef.current = null;
      }
      if (resultado.erro.campo && resultado.erro.campo in estado) {
        const campo = resultado.erro.campo as keyof ErrosWizardProjeto;
        setErros((atual) => ({ ...atual, [campo]: resultado.erro.mensagem }));
      }
      setErroApi(resultado.erro.mensagem);
    } finally {
      emEnvioRef.current = false;
      setEnviando(false);
    }
  }

  const nomeId = `${formId}-nome`;
  const nomeErroId = `${formId}-nome-erro`;
  const descricaoId = `${formId}-descricao`;
  const objetivoId = `${formId}-objetivo`;
  const dataInicioId = `${formId}-data-inicio`;
  const prazoFinalId = `${formId}-prazo-final`;
  const estimativaId = `${formId}-estimativa`;
  const metaSemanalId = `${formId}-meta-semanal`;

  return (
    <div className='mx-auto flex w-full max-w-4xl flex-1 flex-col gap-6 p-4 md:p-6'>
      <header className='flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between'>
        <div className='space-y-1'>
          <div className='flex items-center gap-2 text-xs'>
            <Badge variant='outline' className='gap-1.5 border-[#00FFB2]/40 text-[#00FFB2]'>
              <IconeDoTipoEspaco tipo={espaco.tipo} size={14} />
              <span>Espaço: {espaco.nome}</span>
            </Badge>
          </div>
          <h1 className='text-2xl font-semibold tracking-tight'>Criar novo Projeto</h1>
          <p className='text-muted-foreground text-sm'>
            Configure identificação, ciclo de vida e preferências modulares em quatro etapas.
          </p>
        </div>
        <Button type='button' variant='ghost' size='sm' onClick={tentarCancelar}>
          <IconArrowLeft className='size-4' aria-hidden />
          Voltar ao Espaço
        </Button>
      </header>

      <StepperCadastroProjeto
        etapaAtual={etapa}
        maiorEtapaAlcancada={maiorEtapa}
        aoSelecionar={irParaEtapa}
      />

      {erroApi ? (
        <Alert variant='destructive' role='alert'>
          <IconAlertCircle className='size-4' />
          <AlertTitle>Não foi possível criar o Projeto</AlertTitle>
          <AlertDescription>{erroApi}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        {etapa === 1 ? (
          <>
            <CardHeader>
              <CardTitle>Etapa 01 — Identificação</CardTitle>
              <CardDescription>
                Informe pelo menos o nome do Projeto. Você pode preencher o restante agora ou
                depois.
              </CardDescription>
            </CardHeader>
            <CardContent className='space-y-5'>
              <div className='space-y-2'>
                <div className='flex items-center justify-between'>
                  <Label htmlFor={nomeId}>
                    Nome do Projeto <span aria-hidden>*</span>
                  </Label>
                  <span className='text-muted-foreground text-xs'>
                    {estado.nome.trim().length}/{MAX_NOME_PROJETO}
                  </span>
                </div>
                <Input
                  id={nomeId}
                  value={estado.nome}
                  maxLength={MAX_NOME_PROJETO}
                  placeholder='Ex.: Neo ERP, Portal do Cliente…'
                  aria-invalid={Boolean(erros.nome)}
                  aria-describedby={erros.nome ? nomeErroId : undefined}
                  onChange={(e) => atualizarCampo('nome', e.target.value)}
                />
                {erros.nome ? (
                  <p id={nomeErroId} className='text-destructive text-xs' role='alert'>
                    {erros.nome}
                  </p>
                ) : null}
              </div>

              <div className='space-y-2'>
                <div className='flex items-center justify-between'>
                  <Label htmlFor={descricaoId}>Descrição (opcional)</Label>
                  <span className='text-muted-foreground text-xs'>
                    {estado.descricao.trim().length}/{MAX_DESCRICAO_PROJETO}
                  </span>
                </div>
                <Textarea
                  id={descricaoId}
                  value={estado.descricao}
                  maxLength={MAX_DESCRICAO_PROJETO}
                  rows={3}
                  placeholder='Contextualize o escopo principal deste projeto…'
                  aria-invalid={Boolean(erros.descricao)}
                  onChange={(e) => atualizarCampo('descricao', e.target.value)}
                />
                {erros.descricao ? (
                  <p className='text-destructive text-xs' role='alert'>
                    {erros.descricao}
                  </p>
                ) : null}
              </div>

              <div className='space-y-2'>
                <div className='flex items-center justify-between'>
                  <Label htmlFor={objetivoId}>Objetivo (opcional)</Label>
                  <span className='text-muted-foreground text-xs'>
                    {estado.objetivo.trim().length}/{MAX_OBJETIVO_PROJETO}
                  </span>
                </div>
                <Textarea
                  id={objetivoId}
                  value={estado.objetivo}
                  maxLength={MAX_OBJETIVO_PROJETO}
                  rows={2}
                  placeholder='Qual resultado esperado define sucesso para este projeto?'
                  aria-invalid={Boolean(erros.objetivo)}
                  onChange={(e) => atualizarCampo('objetivo', e.target.value)}
                />
                {erros.objetivo ? (
                  <p className='text-destructive text-xs' role='alert'>
                    {erros.objetivo}
                  </p>
                ) : null}
              </div>

              <div className='space-y-2'>
                <Label>Tipo de Projeto</Label>
                <RadioGroup
                  value={estado.tipo}
                  onValueChange={(valor) =>
                    setEstado((atual) => aplicarMudancaDeTipo(atual, valor as TipoProjeto))
                  }
                  className='grid grid-cols-1 gap-3 sm:grid-cols-2'
                >
                  {TIPOS_DE_PROJETO.map((tipoItem) => {
                    const inputId = `${formId}-tipo-${tipoItem.valor}`;
                    const selecionado = estado.tipo === tipoItem.valor;
                    return (
                      <label
                        key={tipoItem.valor}
                        htmlFor={inputId}
                        className={cn(
                          'flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition-colors',
                          selecionado
                            ? 'border-primary bg-primary/10'
                            : 'border-border/70 hover:border-primary/40'
                        )}
                      >
                        <RadioGroupItem id={inputId} value={tipoItem.valor} className='mt-0.5' />
                        <span className='space-y-0.5'>
                          <span className='block text-sm font-medium'>{tipoItem.rotulo}</span>
                          <span className='text-muted-foreground block text-xs'>
                            {tipoItem.descricao}
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </RadioGroup>
                <p className='text-muted-foreground text-xs'>
                  A vinculação opcional com Clientes estará disponível em uma próxima etapa sem
                  exigir cadastro prévio.
                </p>
              </div>
            </CardContent>
          </>
        ) : null}

        {etapa === 2 ? (
          <>
            <CardHeader>
              <CardTitle>Etapa 02 — Planejamento</CardTitle>
              <CardDescription>
                Escolha o modelo de ciclo de vida, prioridade, metodologia e metas opcionais de
                datas/horas.
              </CardDescription>
            </CardHeader>
            <CardContent className='space-y-6'>
              <div className='space-y-2'>
                <Label>Ciclo de vida</Label>
                <RadioGroup
                  value={estado.ciclo_vida}
                  onValueChange={(valor) =>
                    setEstado((atual) => ({
                      ...atual,
                      ciclo_vida: valor as CicloVidaProjeto,
                      cicloVidaEditadoManualmente: true
                    }))
                  }
                  className='grid grid-cols-1 gap-3 sm:grid-cols-2'
                >
                  {CICLOS_DE_VIDA_PROJETO.map((ciclo) => {
                    const inputId = `${formId}-ciclo-${ciclo.valor}`;
                    const sugerido =
                      estado.tipo === 'desenvolvimento_software' &&
                      ciclo.valor === 'evolucao_continua';
                    return (
                      <label
                        key={ciclo.valor}
                        htmlFor={inputId}
                        className={cn(
                          'flex cursor-pointer items-start gap-3 rounded-xl border p-3.5 transition-colors',
                          estado.ciclo_vida === ciclo.valor
                            ? 'border-primary bg-primary/10'
                            : 'border-border/70 hover:border-primary/40'
                        )}
                      >
                        <RadioGroupItem id={inputId} value={ciclo.valor} className='mt-0.5' />
                        <span className='space-y-1'>
                          <span className='flex items-center gap-2 text-sm font-medium'>
                            <span>{ciclo.rotulo}</span>
                            {sugerido ? <Badge variant='secondary'>Sugerido</Badge> : null}
                          </span>
                          <span className='text-muted-foreground block text-xs'>
                            {ciclo.descricao}
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </RadioGroup>
              </div>

              <div className='grid grid-cols-1 gap-4 sm:grid-cols-2'>
                <div className='space-y-2'>
                  <Label htmlFor={dataInicioId}>Data de início (opcional)</Label>
                  <Input
                    id={dataInicioId}
                    type='date'
                    value={estado.data_inicio}
                    onChange={(e) => atualizarCampo('data_inicio', e.target.value)}
                  />
                </div>

                {estado.ciclo_vida === 'prazo_definido' ? (
                  <div className='space-y-2'>
                    <Label htmlFor={prazoFinalId}>Prazo final (opcional)</Label>
                    <Input
                      id={prazoFinalId}
                      type='date'
                      value={estado.prazo_final}
                      aria-invalid={Boolean(erros.prazo_final)}
                      onChange={(e) => atualizarCampo('prazo_final', e.target.value)}
                    />
                    {erros.prazo_final ? (
                      <p className='text-destructive text-xs' role='alert'>
                        {erros.prazo_final}
                      </p>
                    ) : (
                      <p className='text-muted-foreground text-xs'>
                        Opcional. Projetos sem prazo não são considerados atrasados.
                      </p>
                    )}
                  </div>
                ) : (
                  <div className='space-y-2'>
                    <Label htmlFor={metaSemanalId}>Meta semanal de horas (opcional)</Label>
                    <Input
                      id={metaSemanalId}
                      inputMode='decimal'
                      placeholder='Ex.: 20'
                      value={estado.meta_semanal_horas}
                      aria-invalid={Boolean(erros.meta_semanal_horas)}
                      onChange={(e) => atualizarCampo('meta_semanal_horas', e.target.value)}
                    />
                    {erros.meta_semanal_horas ? (
                      <p className='text-destructive text-xs' role='alert'>
                        {erros.meta_semanal_horas}
                      </p>
                    ) : (
                      <p className='text-muted-foreground text-xs'>
                        De 0 a 168h semanais, independente da meta do Espaço ({espaco.meta_semanal}
                        h).
                      </p>
                    )}
                  </div>
                )}

                <div className='space-y-2'>
                  <Label htmlFor={estimativaId}>Estimativa total de horas (opcional)</Label>
                  <Input
                    id={estimativaId}
                    inputMode='decimal'
                    placeholder='Ex.: 120'
                    value={estado.estimativa_horas}
                    aria-invalid={Boolean(erros.estimativa_horas)}
                    onChange={(e) => atualizarCampo('estimativa_horas', e.target.value)}
                  />
                  {erros.estimativa_horas ? (
                    <p className='text-destructive text-xs' role='alert'>
                      {erros.estimativa_horas}
                    </p>
                  ) : null}
                </div>
              </div>

              <Separator />

              <div className='grid grid-cols-1 gap-4 sm:grid-cols-2'>
                <div className='space-y-2'>
                  <Label>Prioridade</Label>
                  <Select
                    value={estado.prioridade}
                    onValueChange={(valor) =>
                      atualizarCampo('prioridade', valor as PrioridadeProjeto)
                    }
                  >
                    <SelectTrigger className='w-full' aria-label='Prioridade'>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {PRIORIDADES_PROJETO.map((p) => (
                        <SelectItem key={p.valor} value={p.valor}>
                          {p.rotulo}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className='space-y-2'>
                  <Label>Metodologia</Label>
                  <Select
                    value={estado.metodologia}
                    onValueChange={(valor) =>
                      atualizarCampo('metodologia', valor as MetodologiaProjeto)
                    }
                  >
                    <SelectTrigger className='w-full' aria-label='Metodologia'>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {METODOLOGIAS_PROJETO.map((m) => (
                        <SelectItem key={m.valor} value={m.valor}>
                          {m.rotulo}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </>
        ) : null}

        {etapa === 3 ? (
          <>
            <CardHeader>
              <CardTitle>Etapa 03 — Configuração de recursos</CardTitle>
              <CardDescription>
                Escolha quais recursos pretende usar neste Projeto. Apenas suas preferências serão
                salvas agora — sem criar dados fictícios nem exigir conexão Git.
              </CardDescription>
            </CardHeader>
            <CardContent className='space-y-3'>
              {RECURSOS_DE_PROJETO.map((recurso) => {
                const switchId = `${formId}-recurso-${recurso.chave}`;
                const ativo = estado.configuracao[recurso.chave];
                return (
                  <div
                    key={recurso.chave}
                    className='border-border/70 flex items-center justify-between gap-4 rounded-xl border p-3.5'
                  >
                    <div className='space-y-0.5'>
                      <div className='flex items-center gap-2'>
                        <Label htmlFor={switchId} className='cursor-pointer font-medium'>
                          {recurso.rotulo}
                        </Label>
                        {recurso.futura ? (
                          <Badge variant='outline' className='text-[11px] font-normal'>
                            Funcionalidade futura
                          </Badge>
                        ) : null}
                      </div>
                      <p className='text-muted-foreground text-xs'>{recurso.descricao}</p>
                    </div>
                    <Switch
                      id={switchId}
                      aria-label={recurso.rotulo}
                      checked={ativo}
                      onCheckedChange={(marcado) =>
                        setEstado((atual) => ({
                          ...atual,
                          configuracao: { ...atual.configuracao, [recurso.chave]: marcado }
                        }))
                      }
                    />
                  </div>
                );
              })}
            </CardContent>
          </>
        ) : null}

        {etapa === 4 ? (
          <>
            <CardHeader>
              <CardTitle>Etapa 04 — Revisão e criação</CardTitle>
              <CardDescription>
                Confira os dados antes de criar. O Projeto iniciará no status{' '}
                <strong>Planejamento</strong>.
              </CardDescription>
            </CardHeader>
            <CardContent className='space-y-6'>
              <div className='space-y-3'>
                <div className='flex items-center justify-between'>
                  <h2 className='text-sm font-semibold'>Identificação</h2>
                  <Button type='button' variant='ghost' size='sm' onClick={() => setEtapa(1)}>
                    Editar Identificação
                  </Button>
                </div>
                <dl className='grid grid-cols-1 gap-3 text-sm sm:grid-cols-2'>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Espaço proprietário</dt>
                    <dd className='font-medium'>{espaco.nome}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Nome do Projeto</dt>
                    <dd className='font-medium'>{estado.nome.trim()}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Tipo</dt>
                    <dd>{ROTULO_TIPO_PROJETO[estado.tipo]}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Descrição</dt>
                    <dd>{estado.descricao.trim() || 'Não informada'}</dd>
                  </div>
                  <div className='sm:col-span-2'>
                    <dt className='text-muted-foreground text-xs'>Objetivo</dt>
                    <dd>{estado.objetivo.trim() || 'Não informado'}</dd>
                  </div>
                </dl>
              </div>

              <Separator />

              <div className='space-y-3'>
                <div className='flex items-center justify-between'>
                  <h2 className='text-sm font-semibold'>Planejamento</h2>
                  <Button type='button' variant='ghost' size='sm' onClick={() => setEtapa(2)}>
                    Editar Planejamento
                  </Button>
                </div>
                <dl className='grid grid-cols-1 gap-3 text-sm sm:grid-cols-2'>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Ciclo de vida</dt>
                    <dd>{ROTULO_CICLO_VIDA[estado.ciclo_vida]}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Prioridade</dt>
                    <dd>{ROTULO_PRIORIDADE_PROJETO[estado.prioridade]}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Metodologia</dt>
                    <dd>{ROTULO_METODOLOGIA_PROJETO[estado.metodologia]}</dd>
                  </div>
                  <div>
                    <dt className='text-muted-foreground text-xs'>Data de início</dt>
                    <dd>{formatarDataProjeto(estado.data_inicio || null)}</dd>
                  </div>
                  {estado.ciclo_vida === 'prazo_definido' && estado.prazo_final ? (
                    <div>
                      <dt className='text-muted-foreground text-xs'>Prazo final</dt>
                      <dd>{formatarDataProjeto(estado.prazo_final)}</dd>
                    </div>
                  ) : null}
                  {estado.estimativa_horas.trim() ? (
                    <div>
                      <dt className='text-muted-foreground text-xs'>Estimativa total de horas</dt>
                      <dd>
                        {formatarHorasProjeto(
                          Number(estado.estimativa_horas.trim().replace(',', '.'))
                        )}
                      </dd>
                    </div>
                  ) : null}
                  {estado.ciclo_vida === 'evolucao_continua' && estado.meta_semanal_horas.trim() ? (
                    <div>
                      <dt className='text-muted-foreground text-xs'>Meta semanal de horas</dt>
                      <dd>
                        {formatarHorasProjeto(
                          Number(estado.meta_semanal_horas.trim().replace(',', '.'))
                        )}
                      </dd>
                    </div>
                  ) : null}
                </dl>
              </div>

              <Separator />

              <div className='space-y-3'>
                <div className='flex items-center justify-between'>
                  <h2 className='text-sm font-semibold'>Recursos selecionados</h2>
                  <Button type='button' variant='ghost' size='sm' onClick={() => setEtapa(3)}>
                    Editar Recursos
                  </Button>
                </div>
                <ul className='flex flex-wrap gap-2'>
                  {RECURSOS_DE_PROJETO.map((recurso) => {
                    const ativo = estado.configuracao[recurso.chave];
                    return (
                      <li key={recurso.chave}>
                        <Badge variant={ativo ? 'default' : 'outline'}>
                          {recurso.rotulo}: {ativo ? 'Ativado' : 'Desativado'}
                        </Badge>
                      </li>
                    );
                  })}
                </ul>
              </div>
            </CardContent>
          </>
        ) : null}

        <Separator />

        <div className='flex flex-wrap items-center justify-between gap-3 px-6 py-4'>
          <div className='flex items-center gap-2'>
            <Button type='button' variant='outline' onClick={tentarCancelar} disabled={enviando}>
              Cancelar
            </Button>
            {etapa > 1 ? (
              <Button
                type='button'
                variant='ghost'
                onClick={() => irParaEtapa((etapa - 1) as EtapaWizardProjeto)}
                disabled={enviando}
              >
                <IconArrowLeft className='size-4' aria-hidden />
                Voltar
              </Button>
            ) : null}
          </div>

          <div>
            {etapa < 4 ? (
              <Button type='button' onClick={() => irParaEtapa((etapa + 1) as EtapaWizardProjeto)}>
                Avançar
                <IconArrowRight className='size-4' aria-hidden />
              </Button>
            ) : (
              <LoadingButton
                type='button'
                loading={enviando}
                loadingLabel='Criando Projeto…'
                onClick={() => void enviarCriacao()}
              >
                Criar Projeto
              </LoadingButton>
            )}
          </div>
        </div>
      </Card>

      <AlertDialog open={confirmarSaida} onOpenChange={setConfirmarSaida}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Abandonar alterações não salvas?</AlertDialogTitle>
            <AlertDialogDescription>
              Os dados preenchidos neste cadastro serão descartados ao voltar para o Espaço.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Continuar editando</AlertDialogCancel>
            <AlertDialogAction onClick={() => router.push(rotaDoEspaco(espaco.id))}>
              Descartar e sair
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}

/** 0044 AC-1 a AC-4: view dedicada de cadastro de Projeto vinculada ao Espaco Trabalho. */
export function CriarProjetoView({
  espacoId,
  configuracaoInicial
}: {
  espacoId: string;
  configuracaoInicial?: ConfiguracaoModuloProjetosDTO;
}) {
  const contexto = useUsuarioNeo();
  const { getToken } = useAuth();
  const [configuracao, setConfiguracao] = useState<ConfiguracaoModuloProjetosDTO | null>(
    configuracaoInicial ?? null
  );

  const espaco = contexto?.usuario.espacos.find((e) => e.id === espacoId) ?? null;

  useEffect(() => {
    if (configuracaoInicial) return;
    let cancelado = false;
    async function carregarCfg() {
      try {
        const token = await getToken();
        const res = await fetchConfiguracaoProjetosEspaco(token, espacoId);
        if (!cancelado && res.ok) {
          setConfiguracao(res.configuracao);
        }
      } catch {
        // Fallback gracioso para os padrões da constante
      }
    }
    carregarCfg();
    return () => {
      cancelado = true;
    };
  }, [espacoId, configuracaoInicial, getToken]);

  if (!espaco) {
    return (
      <>
        <title>Espaço não encontrado | NEO</title>
        <EspacoNaoEncontrado />
      </>
    );
  }

  if (!espacoSuportaProjetos(espaco.tipo)) {
    return (
      <>
        <title>Acesso indisponível | NEO</title>
        <TipoEspacoNaoSuportado espaco={espaco} />
      </>
    );
  }

  return (
    <>
      <title>Criar novo Projeto | NEO</title>
      <FormularioNovoProjeto
        key={configuracao ? configuracao.atualizado_em : 'padrao'}
        espaco={espaco}
        configuracao={configuracao}
      />
    </>
  );
}
