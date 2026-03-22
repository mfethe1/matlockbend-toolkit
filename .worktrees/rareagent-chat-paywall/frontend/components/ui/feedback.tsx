'use client';

/**
 * @fileoverview Feedback Components
 *
 * Components for displaying feedback to users including success messages,
 * warnings, info notices, and inline validation feedback.
 *
 * @module components/ui/feedback
 *
 * @example
 * // Success feedback
 * <SuccessFeedback title="Saved!" message="Your changes have been saved." />
 *
 * @example
 * // Warning banner
 * <WarningBanner
 *   title="Trial Ending Soon"
 *   message="Your trial expires in 3 days."
 *   action={{ label: "Upgrade Now", onClick: handleUpgrade }}
 * />
 */

import * as React from 'react';
import { cn } from '@/lib/utils';
import { cva, type VariantProps } from 'class-variance-authority';
import {
  CheckCircle2,
  AlertCircle,
  AlertTriangle,
  Info,
  X,
  Loader2,
  ArrowRight,
} from 'lucide-react';
import { Button } from '@/components/ui/button';

// ============================================================================
// Feedback Variants
// ============================================================================

const feedbackVariants = cva(
  'relative rounded-lg border p-4 [&>svg~*]:pl-7 [&>svg+div]:translate-y-[-3px] [&>svg]:absolute [&>svg]:left-4 [&>svg]:top-4',
  {
    variants: {
      variant: {
        success: 'bg-green-50 border-green-200 text-green-800 [&>svg]:text-green-600 dark:bg-green-950 dark:border-green-800 dark:text-green-200',
        warning: 'bg-yellow-50 border-yellow-200 text-yellow-800 [&>svg]:text-yellow-600 dark:bg-yellow-950 dark:border-yellow-800 dark:text-yellow-200',
        error: 'bg-red-50 border-red-200 text-red-800 [&>svg]:text-red-600 dark:bg-red-950 dark:border-red-800 dark:text-red-200',
        info: 'bg-blue-50 border-blue-200 text-blue-800 [&>svg]:text-blue-600 dark:bg-blue-950 dark:border-blue-800 dark:text-blue-200',
      },
    },
    defaultVariants: {
      variant: 'info',
    },
  }
);

// ============================================================================
// Types
// ============================================================================

export interface FeedbackAction {
  label: string;
  onClick: () => void;
  variant?: 'default' | 'outline' | 'link';
}

export interface FeedbackProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof feedbackVariants> {
  /** Title text */
  title?: string;
  /** Message/description */
  message?: string;
  /** Action button */
  action?: FeedbackAction;
  /** Whether the feedback can be dismissed */
  dismissible?: boolean;
  /** Callback when dismissed */
  onDismiss?: () => void;
  /** Custom icon */
  icon?: React.ReactNode;
}

// ============================================================================
// Base Feedback Component
// ============================================================================

const variantIcons = {
  success: CheckCircle2,
  warning: AlertTriangle,
  error: AlertCircle,
  info: Info,
};

export function Feedback({
  className,
  variant = 'info',
  title,
  message,
  action,
  dismissible = false,
  onDismiss,
  icon,
  children,
  ...props
}: FeedbackProps) {
  const Icon = icon ? null : variantIcons[variant!];

  return (
    <div className={cn(feedbackVariants({ variant }), className)} {...props}>
      {icon || (Icon && <Icon className="h-4 w-4" />)}
      <div className="flex-1">
        {title && <h5 className="mb-1 font-medium leading-none tracking-tight">{title}</h5>}
        {message && <div className="text-sm [&_p]:leading-relaxed">{message}</div>}
        {children}
        {action && (
          <Button
            variant={action.variant ?? 'link'}
            size="sm"
            className="mt-2 h-auto p-0"
            onClick={action.onClick}
          >
            {action.label}
            <ArrowRight className="ml-1 h-3 w-3" />
          </Button>
        )}
      </div>
      {dismissible && (
        <button
          onClick={onDismiss}
          className="absolute right-2 top-2 rounded-md p-1 opacity-70 hover:opacity-100"
          aria-label="Dismiss"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}

// ============================================================================
// Specialized Feedback Components
// ============================================================================

export interface SuccessFeedbackProps extends Omit<FeedbackProps, 'variant'> {}

export function SuccessFeedback(props: SuccessFeedbackProps) {
  return <Feedback variant="success" {...props} />;
}

export interface WarningFeedbackProps extends Omit<FeedbackProps, 'variant'> {}

export function WarningFeedback(props: WarningFeedbackProps) {
  return <Feedback variant="warning" {...props} />;
}

export interface ErrorFeedbackProps extends Omit<FeedbackProps, 'variant'> {}

export function ErrorFeedback(props: ErrorFeedbackProps) {
  return <Feedback variant="error" {...props} />;
}

export interface InfoFeedbackProps extends Omit<FeedbackProps, 'variant'> {}

export function InfoFeedback(props: InfoFeedbackProps) {
  return <Feedback variant="info" {...props} />;
}

// ============================================================================
// Banner Components (Full-width)
// ============================================================================

const bannerVariants = cva(
  'flex items-center justify-between gap-4 px-4 py-3 text-sm',
  {
    variants: {
      variant: {
        success: 'bg-green-500 text-white',
        warning: 'bg-yellow-500 text-white',
        error: 'bg-red-500 text-white',
        info: 'bg-blue-500 text-white',
      },
    },
    defaultVariants: {
      variant: 'info',
    },
  }
);

export interface BannerProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof bannerVariants> {
  /** Banner message */
  message: string;
  /** Action button */
  action?: FeedbackAction;
  /** Whether the banner can be dismissed */
  dismissible?: boolean;
  /** Callback when dismissed */
  onDismiss?: () => void;
}

export function Banner({
  className,
  variant,
  message,
  action,
  dismissible = false,
  onDismiss,
  ...props
}: BannerProps) {
  return (
    <div className={cn(bannerVariants({ variant }), className)} {...props}>
      <span className="flex-1">{message}</span>
      <div className="flex items-center gap-2">
        {action && (
          <Button
            variant="secondary"
            size="sm"
            className="h-7 bg-white/20 hover:bg-white/30 text-white border-0"
            onClick={action.onClick}
          >
            {action.label}
          </Button>
        )}
        {dismissible && (
          <button
            onClick={onDismiss}
            className="rounded-md p-1 hover:bg-white/20"
            aria-label="Dismiss"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  );
}

export function SuccessBanner(props: Omit<BannerProps, 'variant'>) {
  return <Banner variant="success" {...props} />;
}

export function WarningBanner(props: Omit<BannerProps, 'variant'>) {
  return <Banner variant="warning" {...props} />;
}

export function ErrorBanner(props: Omit<BannerProps, 'variant'>) {
  return <Banner variant="error" {...props} />;
}

export function InfoBanner(props: Omit<BannerProps, 'variant'>) {
  return <Banner variant="info" {...props} />;
}

// ============================================================================
// Inline Feedback (for forms)
// ============================================================================

export interface InlineFeedbackProps {
  /** Feedback type */
  type: 'success' | 'error' | 'warning' | 'info';
  /** Feedback message */
  message: string;
  /** Additional class names */
  className?: string;
}

export function InlineFeedback({ type, message, className }: InlineFeedbackProps) {
  const colors = {
    success: 'text-green-600',
    error: 'text-red-600',
    warning: 'text-yellow-600',
    info: 'text-blue-600',
  };

  const icons = {
    success: CheckCircle2,
    error: AlertCircle,
    warning: AlertTriangle,
    info: Info,
  };

  const Icon = icons[type];

  return (
    <p className={cn('flex items-center gap-1.5 text-sm', colors[type], className)}>
      <Icon className="h-3.5 w-3.5" />
      {message}
    </p>
  );
}

// ============================================================================
// Action Feedback (for async operations)
// ============================================================================

export type ActionStatus = 'idle' | 'loading' | 'success' | 'error';

export interface ActionFeedbackProps {
  /** Current status */
  status: ActionStatus;
  /** Success message */
  successMessage?: string;
  /** Error message */
  errorMessage?: string;
  /** Loading message */
  loadingMessage?: string;
  /** Duration to show success message (ms) */
  successDuration?: number;
  /** Callback when success message hides */
  onSuccessHide?: () => void;
  /** Additional class names */
  className?: string;
}

export function ActionFeedback({
  status,
  successMessage = 'Done!',
  errorMessage = 'Something went wrong',
  loadingMessage = 'Processing...',
  successDuration = 3000,
  onSuccessHide,
  className,
}: ActionFeedbackProps) {
  const [visible, setVisible] = React.useState(false);

  React.useEffect(() => {
    if (status === 'success') {
      setVisible(true);
      const timer = setTimeout(() => {
        setVisible(false);
        onSuccessHide?.();
      }, successDuration);
      return () => clearTimeout(timer);
    } else if (status === 'error') {
      setVisible(true);
    } else if (status === 'loading') {
      setVisible(true);
    } else {
      setVisible(false);
    }
  }, [status, successDuration, onSuccessHide]);

  if (!visible || status === 'idle') return null;

  return (
    <div className={cn('flex items-center gap-2 text-sm', className)}>
      {status === 'loading' && (
        <>
          <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
          <span className="text-muted-foreground">{loadingMessage}</span>
        </>
      )}
      {status === 'success' && (
        <>
          <CheckCircle2 className="h-4 w-4 text-green-600" />
          <span className="text-green-600">{successMessage}</span>
        </>
      )}
      {status === 'error' && (
        <>
          <AlertCircle className="h-4 w-4 text-red-600" />
          <span className="text-red-600">{errorMessage}</span>
        </>
      )}
    </div>
  );
}

// ============================================================================
// Progress Feedback
// ============================================================================

export interface ProgressFeedbackProps {
  /** Current progress (0-100) */
  progress: number;
  /** Status message */
  message?: string;
  /** Show percentage */
  showPercentage?: boolean;
  /** Additional class names */
  className?: string;
}

export function ProgressFeedback({
  progress,
  message,
  showPercentage = true,
  className,
}: ProgressFeedbackProps) {
  const clampedProgress = Math.min(100, Math.max(0, progress));

  return (
    <div className={cn('space-y-2', className)}>
      <div className="flex items-center justify-between text-sm">
        {message && <span className="text-muted-foreground">{message}</span>}
        {showPercentage && <span className="font-medium">{Math.round(clampedProgress)}%</span>}
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
        <div
          className="h-full bg-primary transition-all duration-300 ease-out"
          style={{ width: `${clampedProgress}%` }}
        />
      </div>
    </div>
  );
}

// ============================================================================
// useFeedback Hook
// ============================================================================

export interface UseFeedbackState {
  type: 'success' | 'error' | 'warning' | 'info' | null;
  message: string;
  visible: boolean;
}

export function useFeedback(autoHideDuration: number = 5000) {
  const [state, setState] = React.useState<UseFeedbackState>({
    type: null,
    message: '',
    visible: false,
  });
  const timerRef = React.useRef<ReturnType<typeof setTimeout>>();

  const show = React.useCallback(
    (type: NonNullable<UseFeedbackState['type']>, message: string) => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
      setState({ type, message, visible: true });

      if (autoHideDuration > 0) {
        timerRef.current = setTimeout(() => {
          setState((s) => ({ ...s, visible: false }));
        }, autoHideDuration);
      }
    },
    [autoHideDuration]
  );

  const hide = React.useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    setState((s) => ({ ...s, visible: false }));
  }, []);

  const success = React.useCallback((message: string) => show('success', message), [show]);
  const error = React.useCallback((message: string) => show('error', message), [show]);
  const warning = React.useCallback((message: string) => show('warning', message), [show]);
  const info = React.useCallback((message: string) => show('info', message), [show]);

  React.useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
    };
  }, []);

  return {
    ...state,
    show,
    hide,
    success,
    error,
    warning,
    info,
  };
}
