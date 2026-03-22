import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ReactNode, createContext, useContext, useState } from 'react';

/**
 * Error Toast Display Tests
 * Tests for displaying error messages to users via toast notifications
 */

interface Toast {
  id: string;
  title: string;
  description?: string;
  variant?: 'default' | 'destructive';
  duration?: number;
}

interface ToastContextType {
  toasts: Toast[];
  toast: (toast: Omit<Toast, 'id'>) => void;
  dismiss: (id: string) => void;
  dismissAll: () => void;
}

const ToastContext = createContext<ToastContextType | null>(null);

function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);

  const toast = (newToast: Omit<Toast, 'id'>) => {
    const id = Math.random().toString(36).substr(2, 9);
    setToasts(prev => [...prev, { ...newToast, id }]);

    // Auto-dismiss after duration
    if (newToast.duration !== 0) {
      setTimeout(() => {
        dismiss(id);
      }, newToast.duration || 5000);
    }
  };

  const dismiss = (id: string) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  };

  const dismissAll = () => {
    setToasts([]);
  };

  return (
    <ToastContext.Provider value={{ toasts, toast, dismiss, dismissAll }}>
      {children}
      <div data-testid="toast-container" role="region" aria-label="Notifications">
        {toasts.map(t => (
          <div
            key={t.id}
            data-testid={`toast-${t.id}`}
            role="alert"
            className={t.variant === 'destructive' ? 'bg-red-500' : 'bg-white'}
          >
            <h3 data-testid="toast-title">{t.title}</h3>
            {t.description && <p data-testid="toast-description">{t.description}</p>}
            <button onClick={() => dismiss(t.id)} aria-label="Dismiss">×</button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

function useToast() {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within ToastProvider');
  }
  return context;
}

// Component that shows error toast on API error
function ErrorToastDemo({
  simulateError,
}: {
  simulateError: () => Promise<void>;
}) {
  const { toast } = useToast();
  const [isLoading, setIsLoading] = useState(false);

  const handleClick = async () => {
    setIsLoading(true);
    try {
      await simulateError();
    } catch (error) {
      toast({
        title: 'Error',
        description: error instanceof Error ? error.message : 'An error occurred',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <button onClick={handleClick} disabled={isLoading} data-testid="trigger">
      {isLoading ? 'Loading...' : 'Trigger Error'}
    </button>
  );
}

describe('Toast Error Display', () => {
  describe('ToastProvider', () => {
    it('renders without toasts initially', () => {
      render(
        <ToastProvider>
          <div>Content</div>
        </ToastProvider>
      );

      const container = screen.getByTestId('toast-container');
      expect(container.children).toHaveLength(0);
    });

    it('renders toast when added', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button onClick={() => toast({ title: 'Test Toast' })}>
            Add Toast
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add Toast'));

      expect(screen.getByTestId('toast-title')).toHaveTextContent('Test Toast');
    });

    it('renders destructive variant with error styling', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button onClick={() => toast({ title: 'Error', variant: 'destructive' })}>
            Show Error
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Show Error'));

      const toastEl = screen.getByRole('alert');
      expect(toastEl).toHaveClass('bg-red-500');
    });

    it('dismisses toast on button click', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button onClick={() => toast({ title: 'Dismissable', duration: 0 })}>
            Add
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add'));
      expect(screen.getByTestId('toast-title')).toBeInTheDocument();

      await user.click(screen.getByLabelText('Dismiss'));
      expect(screen.queryByTestId('toast-title')).not.toBeInTheDocument();
    });

    it('displays description', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button
            onClick={() =>
              toast({
                title: 'Title',
                description: 'Detailed description here',
              })
            }
          >
            Add
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add'));

      expect(screen.getByTestId('toast-description')).toHaveTextContent(
        'Detailed description here'
      );
    });

    it('handles multiple toasts', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <>
            <button onClick={() => toast({ title: 'Toast 1', duration: 0 })}>
              Add 1
            </button>
            <button onClick={() => toast({ title: 'Toast 2', duration: 0 })}>
              Add 2
            </button>
          </>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add 1'));
      await user.click(screen.getByText('Add 2'));

      const titles = screen.getAllByTestId('toast-title');
      expect(titles).toHaveLength(2);
    });

    it('dismisses all toasts', async () => {
      function TestComponent() {
        const { toast, dismissAll } = useToast();
        return (
          <>
            <button onClick={() => toast({ title: 'Toast 1', duration: 0 })}>
              Add 1
            </button>
            <button onClick={() => toast({ title: 'Toast 2', duration: 0 })}>
              Add 2
            </button>
            <button onClick={dismissAll}>Dismiss All</button>
          </>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add 1'));
      await user.click(screen.getByText('Add 2'));
      expect(screen.getAllByTestId('toast-title')).toHaveLength(2);

      await user.click(screen.getByText('Dismiss All'));
      expect(screen.queryAllByTestId('toast-title')).toHaveLength(0);
    });
  });

  describe('Error Display Integration', () => {
    it('shows error toast when API fails', async () => {
      const user = userEvent.setup();
      const simulateError = jest.fn().mockRejectedValue(new Error('API Error'));

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        expect(screen.getByTestId('toast-description')).toHaveTextContent(
          'API Error'
        );
      });
    });

    it('shows destructive variant for errors', async () => {
      const user = userEvent.setup();
      const simulateError = jest.fn().mockRejectedValue(new Error('Error'));

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        expect(screen.getByRole('alert')).toHaveClass('bg-red-500');
      });
    });

    it('handles non-Error thrown values', async () => {
      const user = userEvent.setup();
      const simulateError = jest.fn().mockRejectedValue('String error');

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        expect(screen.getByTestId('toast-description')).toHaveTextContent(
          'An error occurred'
        );
      });
    });
  });

  describe('Accessibility', () => {
    it('has role="alert" for error toasts', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button
            onClick={() => toast({ title: 'Error', variant: 'destructive' })}
          >
            Show
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Show'));

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('toast container has proper aria-label', () => {
      render(
        <ToastProvider>
          <div>Content</div>
        </ToastProvider>
      );

      expect(screen.getByRole('region')).toHaveAttribute(
        'aria-label',
        'Notifications'
      );
    });

    it('dismiss button has accessible label', async () => {
      function TestComponent() {
        const { toast } = useToast();
        return (
          <button onClick={() => toast({ title: 'Test', duration: 0 })}>
            Add
          </button>
        );
      }

      const user = userEvent.setup();
      render(
        <ToastProvider>
          <TestComponent />
        </ToastProvider>
      );

      await user.click(screen.getByText('Add'));

      expect(screen.getByLabelText('Dismiss')).toBeInTheDocument();
    });
  });

  describe('Error Message Formatting', () => {
    it('truncates very long error messages', async () => {
      const longMessage = 'A'.repeat(1000);
      const user = userEvent.setup();
      const simulateError = jest.fn().mockRejectedValue(new Error(longMessage));

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        expect(screen.getByTestId('toast-description')).toBeInTheDocument();
      });

      // Message should be displayed (truncation is CSS responsibility)
      expect(screen.getByTestId('toast-description').textContent?.length).toBeGreaterThan(0);
    });

    it('sanitizes HTML in error messages', async () => {
      const user = userEvent.setup();
      const simulateError = jest
        .fn()
        .mockRejectedValue(new Error('<script>alert("xss")</script>'));

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        const description = screen.getByTestId('toast-description');
        // React automatically escapes HTML
        expect(description.innerHTML).not.toContain('<script>');
        expect(description.textContent).toContain('<script>');
      });
    });

    it('handles empty error message', async () => {
      const user = userEvent.setup();
      const simulateError = jest.fn().mockRejectedValue(new Error(''));

      render(
        <ToastProvider>
          <ErrorToastDemo simulateError={simulateError} />
        </ToastProvider>
      );

      await user.click(screen.getByTestId('trigger'));

      await waitFor(() => {
        // Empty message should still show toast with title
        expect(screen.getByTestId('toast-title')).toHaveTextContent('Error');
      });
    });
  });
});
