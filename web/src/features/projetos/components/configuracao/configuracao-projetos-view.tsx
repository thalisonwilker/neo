'use client';

import { useEffect, useState } from 'react';
import { useAuth } from '@/features/auth/session';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Skeleton } from '@/components/ui/skeleton';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { EspacoNaoEncontrado } from '@/features/espacos/components/espaco-dashboard';
import { useUsuarioNeo } from '@/features/onboarding/components/neo-access-guard';
import { espacoSuportaProjetos } from '@/features/espacos/perfis';
import { TipoEspacoNaoSuportado } from '@/features/projetos/components/criar-projeto-wizard';
import {
  atualizarConfiguracaoProjetosEspaco,
  fetchConfiguracaoProjetosEspaco,
  type AtualizarConfiguracaoModuloProjetosPayload,
  type ConfiguracaoModuloProjetosDTO,
  type PadroesNovosProjetosDTO,
  type PoliticaAlertasPrazoDTO,
  type PoliticaArquivamentoDTO,
  type PoliticaCargaHoraria,
  type PoliticaVisibilidadeListagemDTO,
  type PreferenciasRecursosProjeto
} from '@/lib/api';

import { ConfiguracaoAlertas } from './configuracao-alertas';
import { ConfiguracaoArquivamento } from './configuracao-arquivamento';
import { ConfiguracaoGeral } from './configuracao-geral';
import { ConfiguracaoPlanejamento } from './configuracao-planejamento';
import { ConfiguracaoRecursos } from './configuracao-recursos';
import { ConfiguracaoVisibilidade } from './configuracao-visibilidade';

interface ConfiguracaoProjetosViewProps {
  espacoId: string;
  configuracaoInicial: ConfiguracaoModuloProjetosDTO;
}

export function ConfiguracaoProjetosView({
  espacoId,
  configuracaoInicial
}: ConfiguracaoProjetosViewProps) {
  const { getToken } = useAuth();
  const [salvando, setSalvando] = useState(false);
  const [config, setConfig] = useState<ConfiguracaoModuloProjetosDTO>(configuracaoInicial);

  const handleSalvar = async () => {
    setSalvando(true);
    try {
      const token = await getToken();
      const payload: AtualizarConfiguracaoModuloProjetosPayload = {
        padroes: config.padroes,
        recursos_padrao: config.recursos_padrao,
        politica_carga_horaria: config.politica_carga_horaria,
        alertas: config.alertas,
        visibilidade: config.visibilidade,
        arquivamento: config.arquivamento
      };

      const res = await atualizarConfiguracaoProjetosEspaco(token, espacoId, payload);
      if (res.ok) {
        setConfig(res.configuracao);
        toast.success('Configurações salvas com sucesso!');
      } else {
        toast.error(res.erro.mensagem || 'Erro ao salvar configurações.');
      }
    } catch {
      toast.error('Erro de conexão ao salvar configurações.');
    } finally {
      setSalvando(false);
    }
  };

  return (
    <div className='space-y-6'>
      <div className='flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between'>
        <div>
          <h1 className='text-2xl font-bold tracking-tight text-foreground'>
            Configurações de Projetos
          </h1>
          <p className='text-sm text-muted-foreground'>
            Gerencie padrões de novos cadastros, balanceamento de horas e políticas de governança
            deste Espaço.
          </p>
        </div>
        <Button onClick={handleSalvar} disabled={salvando} className='self-start sm:self-auto'>
          {salvando ? 'Salvando...' : 'Salvar preferências'}
        </Button>
      </div>

      <Tabs defaultValue='geral' className='w-full'>
        <TabsList className='grid w-full grid-cols-3 sm:grid-cols-6 h-auto p-1 gap-1'>
          <TabsTrigger value='geral' className='py-2 text-xs sm:text-sm'>
            Geral
          </TabsTrigger>
          <TabsTrigger value='recursos' className='py-2 text-xs sm:text-sm'>
            Recursos
          </TabsTrigger>
          <TabsTrigger value='planejamento' className='py-2 text-xs sm:text-sm'>
            Planejamento
          </TabsTrigger>
          <TabsTrigger value='alertas' className='py-2 text-xs sm:text-sm'>
            Alertas
          </TabsTrigger>
          <TabsTrigger value='visibilidade' className='py-2 text-xs sm:text-sm'>
            Visibilidade
          </TabsTrigger>
          <TabsTrigger value='arquivamento' className='py-2 text-xs sm:text-sm'>
            Arquivamento
          </TabsTrigger>
        </TabsList>

        <div className='mt-6 rounded-lg border bg-background p-6'>
          <TabsContent value='geral' className='mt-0'>
            <ConfiguracaoGeral
              padroes={config.padroes}
              onChange={(padroes: PadroesNovosProjetosDTO) =>
                setConfig((prev) => ({ ...prev, padroes }))
              }
              disabled={salvando}
            />
          </TabsContent>

          <TabsContent value='recursos' className='mt-0'>
            <ConfiguracaoRecursos
              recursos={config.recursos_padrao}
              onChange={(recursos: PreferenciasRecursosProjeto) =>
                setConfig((prev) => ({ ...prev, recursos_padrao: recursos }))
              }
              disabled={salvando}
            />
          </TabsContent>

          <TabsContent value='planejamento' className='mt-0'>
            <ConfiguracaoPlanejamento
              politica={config.politica_carga_horaria}
              balanco={config.balanco_carga_horaria}
              onChangePolitica={(politica: PoliticaCargaHoraria) =>
                setConfig((prev) => ({ ...prev, politica_carga_horaria: politica }))
              }
              disabled={salvando}
            />
          </TabsContent>

          <TabsContent value='alertas' className='mt-0'>
            <ConfiguracaoAlertas
              alertas={config.alertas}
              onChange={(alertas: PoliticaAlertasPrazoDTO) =>
                setConfig((prev) => ({ ...prev, alertas }))
              }
              disabled={salvando}
            />
          </TabsContent>

          <TabsContent value='visibilidade' className='mt-0'>
            <ConfiguracaoVisibilidade
              visibilidade={config.visibilidade}
              onChange={(visibilidade: PoliticaVisibilidadeListagemDTO) =>
                setConfig((prev) => ({ ...prev, visibilidade }))
              }
              disabled={salvando}
            />
          </TabsContent>

          <TabsContent value='arquivamento' className='mt-0'>
            <ConfiguracaoArquivamento
              arquivamento={config.arquivamento}
              onChange={(arquivamento: PoliticaArquivamentoDTO) =>
                setConfig((prev) => ({ ...prev, arquivamento }))
              }
              disabled={salvando}
            />
          </TabsContent>
        </div>
      </Tabs>
    </div>
  );
}

export function ConfiguracaoModuloProjetosWrapper({
  espacoId,
  configuracaoInicial
}: {
  espacoId: string;
  configuracaoInicial?: ConfiguracaoModuloProjetosDTO;
}) {
  const contexto = useUsuarioNeo();
  const usuario = contexto?.usuario ?? null;
  const { getToken } = useAuth();
  const [config, setConfig] = useState<ConfiguracaoModuloProjetosDTO | null>(
    configuracaoInicial ?? null
  );
  const [carregando, setCarregando] = useState(!configuracaoInicial);
  const [erro, setErro] = useState<string | null>(null);

  const espaco = usuario?.espacos.find((e) => e.id === espacoId);

  useEffect(() => {
    if (configuracaoInicial) return;
    let cancelado = false;
    async function carregar() {
      setCarregando(true);
      setErro(null);
      try {
        const token = await getToken();
        const res = await fetchConfiguracaoProjetosEspaco(token, espacoId);
        if (cancelado) return;
        if (res.ok) {
          setConfig(res.configuracao);
        } else {
          setErro(res.erro.mensagem || 'Não foi possível carregar as configurações.');
        }
      } catch {
        if (!cancelado) {
          setErro('Erro de conexão ao carregar configurações.');
        }
      } finally {
        if (!cancelado) setCarregando(false);
      }
    }
    carregar();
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

  if (carregando) {
    return (
      <div className='space-y-6 p-4 md:p-6' data-testid='config-loading-skeleton'>
        <Skeleton className='h-10 w-64' />
        <Skeleton className='h-6 w-96' />
        <Skeleton className='h-12 w-full' />
        <Skeleton className='h-96 w-full' />
      </div>
    );
  }

  if (erro || !config) {
    return (
      <div className='p-4 md:p-6 space-y-4'>
        <div className='rounded-lg border border-destructive/20 bg-destructive/10 p-4 text-destructive'>
          <p className='text-sm font-medium'>{erro || 'Erro ao carregar configurações.'}</p>
        </div>
        <Button onClick={() => window.location.reload()}>Tentar novamente</Button>
      </div>
    );
  }

  return (
    <>
      <title>Configurações de Projetos | NEO</title>
      <div className='p-4 md:p-6'>
        <ConfiguracaoProjetosView espacoId={espacoId} configuracaoInicial={config} />
      </div>
    </>
  );
}
