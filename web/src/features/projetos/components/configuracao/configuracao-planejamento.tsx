'use client';

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Progress } from '@/components/ui/progress';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import type { BalancoCargaHorariaDTO, PoliticaCargaHoraria } from '@/lib/api';

interface ConfiguracaoPlanejamentoProps {
  politica: PoliticaCargaHoraria;
  balanco: BalancoCargaHorariaDTO;
  onChangePolitica: (politica: PoliticaCargaHoraria) => void;
  disabled?: boolean;
}

export function ConfiguracaoPlanejamento({
  politica,
  balanco,
  onChangePolitica,
  disabled
}: ConfiguracaoPlanejamentoProps) {
  const percentualVisual = Math.min(Math.max(balanco.percentual_comprometimento, 0), 100);

  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>
          Balanceamento de Carga Horária Semanal
        </h3>
        <p className='text-sm text-muted-foreground'>
          Acompanhe a capacidade semanal total do Espaço Trabalho em relação às metas alocadas nos
          Projetos contínuos ativos e defina a política de governança.
        </p>
      </div>

      {/* Painel de Indicadores Operacionais */}
      <div className='grid grid-cols-2 gap-4 sm:grid-cols-4'>
        <Card>
          <CardContent className='p-4'>
            <span className='text-xs font-medium text-muted-foreground'>Meta do Espaço</span>
            <div className='mt-1 text-2xl font-bold text-foreground'>
              {balanco.meta_semanal_espaco}h
            </div>
            <span className='text-[11px] text-muted-foreground'>Capacidade semanal</span>
          </CardContent>
        </Card>

        <Card>
          <CardContent className='p-4'>
            <span className='text-xs font-medium text-muted-foreground'>Horas Alocadas</span>
            <div className='mt-1 text-2xl font-bold text-foreground'>
              {balanco.horas_alocadas_projetos}h
            </div>
            <span className='text-[11px] text-muted-foreground'>Projetos contínuos</span>
          </CardContent>
        </Card>

        <Card>
          <CardContent className='p-4'>
            <span className='text-xs font-medium text-muted-foreground'>Disponível</span>
            <div
              className={`mt-1 text-2xl font-bold ${
                balanco.horas_disponiveis < 0 ? 'text-destructive' : 'text-foreground'
              }`}
            >
              {balanco.horas_disponiveis}h
            </div>
            <span className='text-[11px] text-muted-foreground'>Saldo para alocação</span>
          </CardContent>
        </Card>

        <Card>
          <CardContent className='p-4'>
            <span className='text-xs font-medium text-muted-foreground'>Comprometimento</span>
            <div className='mt-1 flex items-baseline gap-2'>
              <span className='text-2xl font-bold text-foreground'>
                {balanco.percentual_comprometimento}%
              </span>
              {balanco.em_sobrecarga && (
                <Badge variant='destructive' className='text-[10px] px-1.5 py-0.5'>
                  Sobrecarga
                </Badge>
              )}
            </div>
            <span className='text-[11px] text-muted-foreground'>Carga horária semanal</span>
          </CardContent>
        </Card>
      </div>

      {/* Barra de Progresso e Alerta de Sobrecarga */}
      <div className='space-y-2 rounded-lg border bg-card p-4'>
        <div className='flex items-center justify-between text-sm'>
          <span className='font-medium text-foreground'>Utilização da Carga Horária</span>
          <span className='text-muted-foreground'>
            {balanco.horas_alocadas_projetos}h de {balanco.meta_semanal_espaco}h
          </span>
        </div>
        <Progress
          value={percentualVisual}
          className={`h-2.5 ${balanco.em_sobrecarga ? '[&>div]:bg-destructive' : ''}`}
        />
        {balanco.em_sobrecarga && (
          <Alert variant='destructive' className='mt-3'>
            <AlertTitle className='text-sm font-semibold'>Espaço em Sobrecarga</AlertTitle>
            <AlertDescription className='text-xs'>
              A soma das metas semanais dos projetos contínuos ativos (
              {balanco.horas_alocadas_projetos}h) ultrapassa a meta configurada para o Espaço (
              {balanco.meta_semanal_espaco}h).
            </AlertDescription>
          </Alert>
        )}
        {balanco.projetos_continuos_sem_meta > 0 && (
          <p className='mt-2 text-xs text-muted-foreground'>
            Nota: {balanco.projetos_continuos_sem_meta}{' '}
            {balanco.projetos_continuos_sem_meta === 1
              ? 'projeto contínuo ativo não possui'
              : 'projetos contínuos ativos não possuem'}{' '}
            meta semanal informada (não planejados).
          </p>
        )}
      </div>

      {/* Seleção da Política de Carga Horária */}
      <div className='space-y-3'>
        <div>
          <Label className='text-sm font-semibold text-foreground'>Política de Carga Horária</Label>
          <p className='text-xs text-muted-foreground'>
            Define como o sistema se comporta quando novas alocações de horas forem submetidas.
          </p>
        </div>

        <RadioGroup
          value={politica}
          onValueChange={(val) => onChangePolitica(val as PoliticaCargaHoraria)}
          disabled={disabled}
          className='space-y-3'
        >
          <div className='flex items-start space-x-3 rounded-lg border p-4 transition-colors hover:bg-muted/40'>
            <RadioGroupItem value='livre' id='pol-livre' className='mt-1' />
            <div className='space-y-1'>
              <Label htmlFor='pol-livre' className='font-medium text-foreground cursor-pointer'>
                Livre
              </Label>
              <p className='text-xs text-muted-foreground'>
                Permite cadastrar projetos mesmo que a soma semanal ultrapasse a meta total do
                Espaço, sem restrições.
              </p>
            </div>
          </div>

          <div className='flex items-start space-x-3 rounded-lg border p-4 transition-colors hover:bg-muted/40'>
            <RadioGroupItem value='alerta' id='pol-alerta' className='mt-1' />
            <div className='space-y-1'>
              <Label htmlFor='pol-alerta' className='font-medium text-foreground cursor-pointer'>
                Alerta (Padrão)
              </Label>
              <p className='text-xs text-muted-foreground'>
                Informa visualmente quando a meta do Espaço for ultrapassada, mas permite salvar o
                projeto.
              </p>
            </div>
          </div>

          <div className='flex items-start space-x-3 rounded-lg border p-4 transition-colors hover:bg-muted/40'>
            <RadioGroupItem value='restritiva' id='pol-restritiva' className='mt-1' />
            <div className='space-y-1'>
              <Label
                htmlFor='pol-restritiva'
                className='font-medium text-foreground cursor-pointer'
              >
                Restritiva
              </Label>
              <p className='text-xs text-muted-foreground'>
                Impede novas alocações semanais que excedam a meta configurada do Espaço. Projetos
                existentes são preservados.
              </p>
            </div>
          </div>
        </RadioGroup>
      </div>
    </div>
  );
}
