import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useId, type ComponentProps } from 'react';

/** Rótulo, campo e erro das telas de conta. */
export function Campo({
  rotulo,
  erro,
  ...props
}: { rotulo: string; erro?: string } & ComponentProps<typeof Input>) {
  const id = useId();
  return (
    <div className='grid gap-2'>
      <Label htmlFor={id}>{rotulo}</Label>
      <Input
        id={id}
        required
        aria-invalid={erro ? true : undefined}
        aria-describedby={erro ? `${id}-erro` : undefined}
        {...props}
      />
      {erro ? (
        <p id={`${id}-erro`} role='alert' className='text-destructive text-sm'>
          {erro}
        </p>
      ) : null}
    </div>
  );
}
