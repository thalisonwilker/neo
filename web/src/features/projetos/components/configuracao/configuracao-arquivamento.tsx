'use client';

import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import type { PoliticaArquivamentoDTO } from '@/lib/api';

interface ConfiguracaoArquivamentoProps {
  arquivamento: PoliticaArquivamentoDTO;
  onChange: (arquivamento: PoliticaArquivamentoDTO) => void;
  disabled?: boolean;
}

export function ConfiguracaoArquivamento({
  arquivamento,
  onChange,
  disabled
}: ConfiguracaoArquivamentoProps) {
  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>
          Política de Arquivamento de Projetos
        </h3>
        <p className='text-sm text-muted-foreground'>
          Defina as regras temporais para recolhimento de projetos inativos, concluídos ou
          cancelados. O arquivamento preserva 100% dos dados históricos sem exclusão física.
        </p>
      </div>

      <div className='space-y-4 rounded-lg border bg-card p-4'>
        <div className='flex items-center justify-between'>
          <div className='space-y-0.5'>
            <Label
              htmlFor='switch-arquivamento-ativo'
              className='text-sm font-medium text-foreground cursor-pointer'
            >
              Ativar arquivamento automático
            </Label>
            <p className='text-xs text-muted-foreground'>
              Define a governança de arquivamento programado para projetos elegíveis.
            </p>
          </div>
          <Switch
            id='switch-arquivamento-ativo'
            checked={arquivamento.ativo}
            onCheckedChange={(checked) => onChange({ ...arquivamento, ativo: checked })}
            disabled={disabled}
            aria-label='Ativar arquivamento automático'
          />
        </div>

        {arquivamento.ativo && (
          <div className='space-y-4 border-t pt-4'>
            <div className='grid grid-cols-1 gap-4 sm:grid-cols-3'>
              <div className='space-y-2'>
                <Label htmlFor='input-dias-conclusao'>Dias após conclusão</Label>
                <Input
                  id='input-dias-conclusao'
                  type='number'
                  min={1}
                  max={365}
                  value={arquivamento.dias_apos_conclusao ?? 30}
                  onChange={(e) => {
                    const val = Math.max(1, Math.min(365, Number(e.target.value) || 1));
                    onChange({ ...arquivamento, dias_apos_conclusao: val });
                  }}
                  disabled={disabled}
                />
                <p className='text-[11px] text-muted-foreground'>Padrão: 30 dias</p>
              </div>

              <div className='space-y-2'>
                <Label htmlFor='input-dias-cancelamento'>Dias após cancelamento</Label>
                <Input
                  id='input-dias-cancelamento'
                  type='number'
                  min={1}
                  max={365}
                  value={arquivamento.dias_apos_cancelamento ?? 30}
                  onChange={(e) => {
                    const val = Math.max(1, Math.min(365, Number(e.target.value) || 1));
                    onChange({ ...arquivamento, dias_apos_cancelamento: val });
                  }}
                  disabled={disabled}
                />
                <p className='text-[11px] text-muted-foreground'>Padrão: 30 dias</p>
              </div>

              <div className='space-y-2'>
                <Label htmlFor='input-dias-inatividade'>Dias de inatividade</Label>
                <Input
                  id='input-dias-inatividade'
                  type='number'
                  min={1}
                  max={365}
                  value={arquivamento.dias_inatividade ?? 90}
                  onChange={(e) => {
                    const val = Math.max(1, Math.min(365, Number(e.target.value) || 1));
                    onChange({ ...arquivamento, dias_inatividade: val });
                  }}
                  disabled={disabled}
                />
                <p className='text-[11px] text-muted-foreground'>
                  Sem atualizações (padrão: 90 dias)
                </p>
              </div>
            </div>

            <div className='rounded-md bg-muted/50 p-3 text-xs text-muted-foreground'>
              Aviso: Esta tela salva as diretrizes de governança deste Espaço. A rotina automática
              em lote de arquivamento será ativada em ciclo futuro sem afetar projetos em andamento.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
