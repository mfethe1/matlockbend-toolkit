'use client';

/**
 * @fileoverview Confirmation Dialog Component
 *
 * A reusable confirmation dialog for destructive or important actions.
 * Supports customizable titles, descriptions, and action buttons.
 *
 * @module components/ui/confirm-dialog
 *
 * @example
 * // Basic usage
 * <ConfirmDialog
 *   open={showConfirm}
 *   onOpenChange={setShowConfirm}
 *   title="Delete Item"
 *   description="Are you sure you want to delete this item? This action cannot be undone."
 *   onConfirm={handleDelete}
 * />
 *
 * @example
 * // With custom buttons
 * <ConfirmDialog
 *   open={showConfirm}
 *   onOpenChange={setShowConfirm}
 *   title="Publish Changes"
 *   description="This will make your changes visible to all users."
 *   confirmText="Publish"
 *   cancelText="Keep Draft"
 *   variant="default"
 *   onConfirm={handlePublish}
 * />
 */

import * as React from 'react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import { cn } from '@/lib/utils';
import { Loader2 } from 'lucide-react';

export interface ConfirmDialogProps {
  /** Whether the dialog is open */
  open: boolean;
  /** Callback when open state changes */
  onOpenChange: (open: boolean) => void;
  /** Dialog title */
  title: string;
  /** Dialog description/message */
  description: string;
  /** Callback when user confirms */
  onConfirm: () => void | Promise<void>;
  /** Callback when user cancels (optional) */
  onCancel?: () => void;
  /** Text for the confirm button */
  confirmText?: string;
  /** Text for the cancel button */
  cancelText?: string;
  /** Variant determines the confirm button style */
  variant?: 'default' | 'destructive';
  /** Whether the action is in progress */
  loading?: boolean;
  /** Disable the confirm button */
  disabled?: boolean;
  /** Icon to show in the header */
  icon?: React.ReactNode;
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  onConfirm,
  onCancel,
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  variant = 'destructive',
  loading = false,
  disabled = false,
  icon,
}: ConfirmDialogProps) {
  const [isProcessing, setIsProcessing] = React.useState(false);

  const handleConfirm = async () => {
    try {
      setIsProcessing(true);
      await onConfirm();
      onOpenChange(false);
    } catch (error) {
      // Let the caller handle the error
      console.error('Confirmation action failed:', error);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleCancel = () => {
    onCancel?.();
    onOpenChange(false);
  };

  const isLoading = loading || isProcessing;

  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          {icon && <div className="mb-2">{icon}</div>}
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel onClick={handleCancel} disabled={isLoading}>
            {cancelText}
          </AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={disabled || isLoading}
            className={cn(
              variant === 'destructive' &&
                'bg-destructive text-destructive-foreground hover:bg-destructive/90'
            )}
          >
            {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {confirmText}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

// ============================================================================
// Specialized Confirm Dialogs
// ============================================================================

export interface DeleteConfirmDialogProps
  extends Omit<ConfirmDialogProps, 'title' | 'confirmText' | 'variant'> {
  /** Name of the item being deleted */
  itemName?: string;
  /** Type of item (e.g., "ticket", "user", "project") */
  itemType?: string;
}

/**
 * Pre-configured delete confirmation dialog.
 */
export function DeleteConfirmDialog({
  itemName,
  itemType = 'item',
  description,
  ...props
}: DeleteConfirmDialogProps) {
  const defaultDescription = itemName
    ? `Are you sure you want to delete "${itemName}"? This action cannot be undone.`
    : `Are you sure you want to delete this ${itemType}? This action cannot be undone.`;

  return (
    <ConfirmDialog
      {...props}
      title={`Delete ${itemType.charAt(0).toUpperCase() + itemType.slice(1)}`}
      description={description || defaultDescription}
      confirmText="Delete"
      variant="destructive"
    />
  );
}

export interface UnsavedChangesDialogProps
  extends Omit<ConfirmDialogProps, 'title' | 'description' | 'confirmText' | 'cancelText' | 'variant'> {
  /** Text for the "discard" action */
  discardText?: string;
  /** Text for the "keep editing" action */
  keepEditingText?: string;
}

/**
 * Dialog for unsaved changes warning.
 */
export function UnsavedChangesDialog({
  discardText = 'Discard Changes',
  keepEditingText = 'Keep Editing',
  ...props
}: UnsavedChangesDialogProps) {
  return (
    <ConfirmDialog
      {...props}
      title="Unsaved Changes"
      description="You have unsaved changes. Are you sure you want to leave? Your changes will be lost."
      confirmText={discardText}
      cancelText={keepEditingText}
      variant="destructive"
    />
  );
}

// ============================================================================
// useConfirmDialog Hook
// ============================================================================

export interface UseConfirmDialogOptions {
  /** Default title */
  title?: string;
  /** Default description */
  description?: string;
  /** Default confirm text */
  confirmText?: string;
  /** Default cancel text */
  cancelText?: string;
  /** Default variant */
  variant?: 'default' | 'destructive';
}

export interface ConfirmDialogState {
  open: boolean;
  title: string;
  description: string;
  confirmText: string;
  cancelText: string;
  variant: 'default' | 'destructive';
  onConfirm: () => void | Promise<void>;
}

/**
 * Hook for programmatic confirmation dialogs.
 *
 * @example
 * const { confirm, ConfirmDialogComponent } = useConfirmDialog();
 *
 * const handleDelete = async () => {
 *   const confirmed = await confirm({
 *     title: 'Delete Item',
 *     description: 'Are you sure?',
 *   });
 *   if (confirmed) {
 *     // Perform delete
 *   }
 * };
 *
 * return (
 *   <>
 *     <button onClick={handleDelete}>Delete</button>
 *     <ConfirmDialogComponent />
 *   </>
 * );
 */
export function useConfirmDialog(defaults: UseConfirmDialogOptions = {}) {
  const [state, setState] = React.useState<ConfirmDialogState | null>(null);
  const resolveRef = React.useRef<((value: boolean) => void) | null>(null);

  const confirm = React.useCallback(
    (options: Partial<UseConfirmDialogOptions> = {}): Promise<boolean> => {
      return new Promise((resolve) => {
        resolveRef.current = resolve;
        setState({
          open: true,
          title: options.title ?? defaults.title ?? 'Confirm',
          description: options.description ?? defaults.description ?? 'Are you sure?',
          confirmText: options.confirmText ?? defaults.confirmText ?? 'Confirm',
          cancelText: options.cancelText ?? defaults.cancelText ?? 'Cancel',
          variant: options.variant ?? defaults.variant ?? 'default',
          onConfirm: () => {
            resolveRef.current?.(true);
            resolveRef.current = null;
          },
        });
      });
    },
    [defaults]
  );

  const handleOpenChange = React.useCallback((open: boolean) => {
    if (!open) {
      resolveRef.current?.(false);
      resolveRef.current = null;
      setState(null);
    }
  }, []);

  const ConfirmDialogComponent = React.useCallback(() => {
    if (!state) return null;
    return (
      <ConfirmDialog
        open={state.open}
        onOpenChange={handleOpenChange}
        title={state.title}
        description={state.description}
        confirmText={state.confirmText}
        cancelText={state.cancelText}
        variant={state.variant}
        onConfirm={state.onConfirm}
      />
    );
  }, [state, handleOpenChange]);

  return { confirm, ConfirmDialogComponent };
}
