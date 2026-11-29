'use client';

import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import type { PoliticaAlertasPrazoDTO } from '@/lib/api';

interface ConfiguracaoAlertasProps {
  alertas: PoliticaAlertasPrazoDTO;
  onChange: (alertas: PoliticaAlertasPrazoDTO) => void;
  disabled?: boolean;
}

const OPCOES_DIAS = [1, 3, 7, 15, 30];

export function ConfiguracaoAlertas({ alertas, onChange, disabled }: ConfiguracaoAlertasProps) {
  const isCustomizado = !OPCOES_DIAS.includes(alertas.dias_antecedencia);

  return (
    <div className='space-y-6'>
      <div>
        <h3 className='text-base font-semibold text-foreground'>Alertas de Prazos de Vencimento</h3>
        <p className='text-sm text-muted-foreground'>
          Configure a política de antecedência e sinalização para Projetos com prazo final definido.
          Esta configuração é uma política declarativa e não dispara notificações push ou e-mails
          fictícios.
        </p>
      </div>

      <div className='space-y-4 rounded-lg border bg-card p-4'>
        <div className='flex items-center justify-between'>
          <div className='space-y-0.5'>
            <Label
              htmlFor='switch-alertas-ativo'
              className='text-sm font-medium text-foreground cursor-pointer'
            >
              Ativar alertas de prazo
            </Label>
            <p className='text-xs text-muted-foreground'>
              Habilita sinalização visual preventiva para projetos próximos do vencimento.
            </p>
          </div>
          <Switch
            id='switch-alertas-ativo'
            checked={alertas.ativo}
            onCheckedChange={(checked) => onChange({ ...alertas, ativo: checked })}
            disabled={disabled}
            aria-label='Ativar alertas de prazo'
          />
        </div>

        {alertas.ativo && (
          <div className='space-y-4 border-t pt-4'>
            <div className='grid grid-cols-1 gap-4 sm:grid-cols-2'>
              <div className='space-y-2'>
                <Label htmlFor='select-dias-antecedencia'>Antecedência de Alerta</Label>
                <Select
                  value={isCustomizado ? 'personalizado' : String(alertas.dias_antecedencia)}
                  onValueChange={(val) => {
                    if (val === 'personalizado') {
                      onChange({ ...alertas, dias_antecedencia: 7 });
                    } else {
                      onChange({ ...alertas, dias_antecedencia: Number(val) });
                    }
                  }}
                  disabled={disabled}
                >
                  <SelectTrigger id='select-dias-antecedencia'>
                    <SelectValue placeholder='Selecione a antecedência' />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value='1'>1 dia de antecedência</SelectItem>
                    <SelectItem value='3'>3 dias de antecedência</SelectItem>
                    <SelectItem value='7'>7 dias de antecedência (padrão)</SelectItem>
                    <SelectItem value='15'>15 dias de antecedência</SelectItem>
                    <SelectItem value='30'>30 dias de antecedência</SelectItem>
                    <SelectItem value='personalizado'>Personalizado...</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {isCustomizado && (
                <div className='space-y-2'>
                  <Label htmlFor='input-dias-personalizado'>Dias personalizados (1 a 365)</Label>
                  <Input
                    id='input-dias-personalizado'
                    type='number'
                    min={1}
                    max={365}
                    value={alertas.dias_antecedencia}
                    onChange={(e) => {
                      const val = Math.max(1, Math.min(365, Number(e.target.value) || 1));
                      onChange({ ...alertas, dias_antecedencia: val });
                    }}
                    disabled={disabled}
                  />
                </div>
              )}
            </div>

            <div className='space-y-3 pt-2'>
              <div className='flex items-center justify-between'>
                <div className='space-y-0.5'>
                  <Label
                    htmlFor='switch-prazo-proximo'
                    className='text-sm font-medium text-foreground cursor-pointer'
                  >
                    Alertar para Projetos com prazo próximo
                  </Label>
                  <p className='text-xs text-muted-foreground'>
                    Exibe indicador de atenção quando o prazo estiver dentro da antecedência
                    configurada.
                  </p>
                </div>
                <Switch
                  id='switch-prazo-proximo'
                  checked={alertas.alerta_prazo_proximo}
                  onCheckedChange={(checked) =>
                    onChange({ ...alertas, alerta_prazo_proximo: checked })
                  }
                  disabled={disabled}
                  aria-label='Alertar para projetos com prazo próximo'
                />
              </div>

              <div className='flex items-center justify-between'>
                <div className='space-y-0.5'>
                  <Label
                    htmlFor='switch-prazo-vencido'
                    className='text-sm font-medium text-foreground cursor-pointer'
                  >
                    Alertar para Projetos com prazo vencido
                  </Label>
                  <p className='text-xs text-muted-foreground'>
                    Exibe indicador de atraso caso o prazo final expire sem conclusão do projeto.
                  </p>
                </div>
                <Switch
                  id='switch-prazo-vencido'
                  checked={alertas.alerta_prazo_vencido}
                  onCheckedChange={(checked) =>
                    onChange({ ...alertas, alerta_prazo_vencido: checked })
                  }
                  disabled={disabled}
                  aria-label='Alertar para projetos com prazo vencido'
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
