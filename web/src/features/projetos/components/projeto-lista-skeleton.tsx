import { Card } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

export function ProjetoListaSkeleton({ quantidade = 3 }: { quantidade?: number }) {
  return (
    <div className='flex flex-col gap-3' data-testid='projeto-lista-skeleton'>
      {Array.from({ length: quantidade }).map((_, i) => (
        <Card key={i} className='p-4 space-y-3.5'>
          <div className='flex items-start justify-between gap-4'>
            <div className='space-y-2 flex-1'>
              <div className='flex items-center gap-2'>
                <Skeleton className='h-5 w-44' />
                <Skeleton className='h-5 w-20' />
                <Skeleton className='h-5 w-28' />
              </div>
              <Skeleton className='h-3.5 w-64' />
            </div>
            <div className='flex items-center gap-1.5'>
              <Skeleton className='h-8 w-20' />
              <Skeleton className='h-8 w-16' />
            </div>
          </div>
          <div className='border-t pt-3 grid grid-cols-2 sm:grid-cols-4 gap-3'>
            <Skeleton className='h-7 w-full' />
            <Skeleton className='h-7 w-full' />
            <Skeleton className='h-7 w-full' />
            <Skeleton className='h-7 w-full' />
          </div>
        </Card>
      ))}
    </div>
  );
}
