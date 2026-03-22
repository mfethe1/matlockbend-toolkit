'use client';

import * as React from 'react';
import {
  FileQuestion,
  Inbox,
  Search,
  AlertCircle,
  FolderOpen,
  Users,
  CreditCard,
  Bell,
  type LucideIcon,
} from 'lucide-react';
import { Button } from './button';
import { cn } from '@/lib/utils';

/**
 * Empty state configuration
 */
interface EmptyStateProps {
  /** Icon to display */
  icon?: LucideIcon;
  /** Main title */
  title: string;
  /** Description text */
  description?: string;
  /** Primary action button */
  action?: {
    label: string;
    onClick: () => void;
  };
  /** Secondary action button */
  secondaryAction?: {
    label: string;
    onClick: () => void;
  };
  /** Additional CSS classes */
  className?: string;
  /** Size variant */
  size?: 'sm' | 'md' | 'lg';
}

/**
 * Generic empty state component
 *
 * Use this when a list or section has no content to display.
 *
 * @example
 * <EmptyState
 *   icon={Inbox}
 *   title="No tickets yet"
 *   description="Create your first ticket to get started"
 *   action={{ label: "Create Ticket", onClick: handleCreate }}
 * />
 */
export function EmptyState({
  icon: Icon = FileQuestion,
  title,
  description,
  action,
  secondaryAction,
  className,
  size = 'md',
}: EmptyStateProps) {
  const sizeClasses = {
    sm: {
      container: 'py-6',
      icon: 'h-8 w-8',
      iconWrapper: 'h-12 w-12',
      title: 'text-sm font-medium',
      description: 'text-xs',
    },
    md: {
      container: 'py-10',
      icon: 'h-10 w-10',
      iconWrapper: 'h-16 w-16',
      title: 'text-base font-semibold',
      description: 'text-sm',
    },
    lg: {
      container: 'py-16',
      icon: 'h-12 w-12',
      iconWrapper: 'h-20 w-20',
      title: 'text-lg font-semibold',
      description: 'text-base',
    },
  };

  const sizes = sizeClasses[size];

  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center text-center',
        sizes.container,
        className
      )}
    >
      <div
        className={cn(
          'mb-4 flex items-center justify-center rounded-full bg-muted',
          sizes.iconWrapper
        )}
      >
        <Icon className={cn('text-muted-foreground', sizes.icon)} />
      </div>
      <h3 className={cn('mb-1', sizes.title)}>{title}</h3>
      {description && (
        <p className={cn('mb-4 max-w-sm text-muted-foreground', sizes.description)}>
          {description}
        </p>
      )}
      {(action || secondaryAction) && (
        <div className="flex gap-3">
          {action && (
            <Button onClick={action.onClick} size={size === 'sm' ? 'sm' : 'default'}>
              {action.label}
            </Button>
          )}
          {secondaryAction && (
            <Button
              onClick={secondaryAction.onClick}
              variant="outline"
              size={size === 'sm' ? 'sm' : 'default'}
            >
              {secondaryAction.label}
            </Button>
          )}
        </div>
      )}
    </div>
  );
}

/**
 * Pre-configured empty states for common use cases
 */

export function EmptyInbox({
  onAction,
  className,
}: {
  onAction?: () => void;
  className?: string;
}) {
  return (
    <EmptyState
      icon={Inbox}
      title="Your inbox is empty"
      description="You're all caught up! New items will appear here."
      className={className}
    />
  );
}

export function EmptySearchResults({
  query,
  onClear,
  className,
}: {
  query?: string;
  onClear?: () => void;
  className?: string;
}) {
  return (
    <EmptyState
      icon={Search}
      title="No results found"
      description={
        query
          ? `We couldn't find anything matching "${query}". Try different keywords.`
          : 'Try adjusting your search or filters.'
      }
      action={onClear ? { label: 'Clear search', onClick: onClear } : undefined}
      className={className}
    />
  );
}

export function EmptyTickets({
  onCreateTicket,
  className,
}: {
  onCreateTicket?: () => void;
  className?: string;
}) {
  return (
    <EmptyState
      icon={FolderOpen}
      title="No tickets yet"
      description="Create your first ticket to start tracking issues and tasks."
      action={onCreateTicket ? { label: 'Create ticket', onClick: onCreateTicket } : undefined}
      className={className}
    />
  );
}

export function EmptyTeamMembers({
  onInvite,
  className,
}: {
  onInvite?: () => void;
  className?: string;
}) {
  return (
    <EmptyState
      icon={Users}
      title="No team members"
      description="Invite your team to collaborate on projects together."
      action={onInvite ? { label: 'Invite team member', onClick: onInvite } : undefined}
      className={className}
    />
  );
}

export function EmptyInvoices({ className }: { className?: string }) {
  return (
    <EmptyState
      icon={CreditCard}
      title="No invoices yet"
      description="Your billing history will appear here once you have transactions."
      className={className}
    />
  );
}

export function EmptyNotifications({ className }: { className?: string }) {
  return (
    <EmptyState
      icon={Bell}
      title="No notifications"
      description="You're all caught up! We'll notify you when something new happens."
      className={className}
      size="sm"
    />
  );
}

export function ErrorState({
  message = 'Something went wrong',
  onRetry,
  className,
}: {
  message?: string;
  onRetry?: () => void;
  className?: string;
}) {
  return (
    <EmptyState
      icon={AlertCircle}
      title="Error"
      description={message}
      action={onRetry ? { label: 'Try again', onClick: onRetry } : undefined}
      className={className}
    />
  );
}
