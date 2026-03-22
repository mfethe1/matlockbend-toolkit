import { cn } from '@/lib/utils';

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

export function LoadingSpinner({ size = 'md', className }: LoadingSpinnerProps) {
  const sizeClasses = {
    sm: 'h-4 w-4',
    md: 'h-8 w-8',
    lg: 'h-12 w-12',
  };

  return (
    <div
      className={cn(
        'animate-spin rounded-full border-2 border-muted border-t-primary',
        sizeClasses[size],
        className
      )}
    />
  );
}

export function LoadingPage() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <div className="text-center">
        <LoadingSpinner size="lg" className="mx-auto" />
        <p className="mt-4 text-sm text-muted-foreground">Loading...</p>
      </div>
    </div>
  );
}

export function LoadingCard() {
  return (
    <div className="rounded-lg border p-6 animate-pulse">
      <div className="h-4 bg-muted rounded w-1/4 mb-4" />
      <div className="h-3 bg-muted rounded w-full mb-2" />
      <div className="h-3 bg-muted rounded w-3/4" />
    </div>
  );
}

export function LoadingSkeleton({ className }: { className?: string }) {
  return (
    <div className={cn('animate-pulse rounded bg-muted', className)} />
  );
}

/**
 * Table row skeleton for list views
 */
export function LoadingTableRow({ columns = 4 }: { columns?: number }) {
  return (
    <div className="flex items-center gap-4 border-b py-4">
      {Array.from({ length: columns }).map((_, i) => (
        <LoadingSkeleton
          key={i}
          className={cn('h-4', i === 0 ? 'w-1/4' : 'w-1/6')}
        />
      ))}
    </div>
  );
}

/**
 * Table skeleton for list pages
 */
export function LoadingTable({ rows = 5, columns = 4 }: { rows?: number; columns?: number }) {
  return (
    <div className="rounded-lg border">
      <div className="border-b bg-muted/30 px-4 py-3">
        <div className="flex items-center gap-4">
          {Array.from({ length: columns }).map((_, i) => (
            <LoadingSkeleton key={i} className="h-3 w-20" />
          ))}
        </div>
      </div>
      <div className="divide-y px-4">
        {Array.from({ length: rows }).map((_, i) => (
          <LoadingTableRow key={i} columns={columns} />
        ))}
      </div>
    </div>
  );
}

/**
 * Avatar with text skeleton
 */
export function LoadingAvatarWithText() {
  return (
    <div className="flex items-center gap-3">
      <LoadingSkeleton className="h-10 w-10 rounded-full" />
      <div className="space-y-2">
        <LoadingSkeleton className="h-4 w-32" />
        <LoadingSkeleton className="h-3 w-24" />
      </div>
    </div>
  );
}

/**
 * Stats card skeleton
 */
export function LoadingStatsCard() {
  return (
    <div className="rounded-lg border p-6">
      <div className="flex items-center justify-between">
        <LoadingSkeleton className="h-4 w-24" />
        <LoadingSkeleton className="h-8 w-8 rounded" />
      </div>
      <LoadingSkeleton className="mt-4 h-8 w-20" />
      <LoadingSkeleton className="mt-2 h-3 w-32" />
    </div>
  );
}

/**
 * Dashboard stats grid skeleton
 */
export function LoadingStatsGrid({ count = 4 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <LoadingStatsCard key={i} />
      ))}
    </div>
  );
}

/**
 * Form skeleton
 */
export function LoadingForm({ fields = 3 }: { fields?: number }) {
  return (
    <div className="space-y-6">
      {Array.from({ length: fields }).map((_, i) => (
        <div key={i} className="space-y-2">
          <LoadingSkeleton className="h-4 w-24" />
          <LoadingSkeleton className="h-10 w-full" />
        </div>
      ))}
      <LoadingSkeleton className="h-10 w-32" />
    </div>
  );
}

/**
 * Ticket/issue card skeleton
 */
export function LoadingTicketCard() {
  return (
    <div className="rounded-lg border p-4 animate-pulse">
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <LoadingSkeleton className="h-5 w-48" />
          <LoadingSkeleton className="h-4 w-64" />
        </div>
        <LoadingSkeleton className="h-6 w-16 rounded-full" />
      </div>
      <div className="mt-4 flex items-center gap-4">
        <LoadingSkeleton className="h-6 w-6 rounded-full" />
        <LoadingSkeleton className="h-4 w-24" />
        <LoadingSkeleton className="h-4 w-20" />
      </div>
    </div>
  );
}

/**
 * Ticket list skeleton
 */
export function LoadingTicketList({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-4">
      {Array.from({ length: count }).map((_, i) => (
        <LoadingTicketCard key={i} />
      ))}
    </div>
  );
}
