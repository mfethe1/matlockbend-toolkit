'use client';

/**
 * @fileoverview UI Components Barrel Export
 *
 * Re-exports all UI components for convenient imports.
 *
 * @module components/ui
 *
 * @example
 * import { Button, Card, LoadingSpinner, EmptyState } from '@/components/ui';
 */

// Core components
export { Button, buttonVariants } from './button';
export { Input } from './input';
export { Label } from './label';
export {
  Card,
  CardHeader,
  CardFooter,
  CardTitle,
  CardDescription,
  CardContent,
} from './card';
export { Badge, badgeVariants } from './badge';
export { Avatar, AvatarImage, AvatarFallback } from './avatar';
export { Progress } from './progress';
export { Separator } from './separator';
export { Switch } from './switch';

// Form components
export {
  Select,
  SelectGroup,
  SelectValue,
  SelectTrigger,
  SelectContent,
  SelectLabel,
  SelectItem,
  SelectSeparator,
  SelectScrollUpButton,
  SelectScrollDownButton,
} from './select';

// Layout components
export { Tabs, TabsList, TabsTrigger, TabsContent } from './tabs';
export {
  Accordion,
  AccordionItem,
  AccordionTrigger,
  AccordionContent,
} from './accordion';
export {
  Dialog,
  DialogPortal,
  DialogOverlay,
  DialogClose,
  DialogTrigger,
  DialogContent,
  DialogHeader,
  DialogFooter,
  DialogTitle,
  DialogDescription,
} from './dialog';
export {
  DropdownMenu,
  DropdownMenuTrigger,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuCheckboxItem,
  DropdownMenuRadioItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuGroup,
  DropdownMenuPortal,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuRadioGroup,
} from './dropdown-menu';

// Loading states
export {
  LoadingSpinner,
  LoadingPage,
  LoadingCard,
  LoadingSkeleton,
  LoadingTableRow,
  LoadingTable,
  LoadingAvatarWithText,
  LoadingStatsCard,
  LoadingStatsGrid,
  LoadingForm,
  LoadingTicketCard,
  LoadingTicketList,
} from './loading';

// Empty states
export {
  EmptyState,
  EmptyInbox,
  EmptySearchResults,
  EmptyTickets,
  EmptyTeamMembers,
  EmptyInvoices,
  EmptyNotifications,
  ErrorState,
} from './empty-state';

// Error handling
export {
  ErrorBoundary,
  ErrorFallback,
  PageErrorFallback,
  InlineError,
} from './error-boundary';

// Toast notifications
export {
  Toast,
  ToastAction,
  ToastClose,
  ToastDescription,
  ToastProvider,
  ToastTitle,
  ToastViewport,
  type ToastProps,
  type ToastActionElement,
} from './toast';
export { Toaster } from './toaster';
export { useToast, toast } from './use-toast';

// Skeleton loading states
export {
  Skeleton,
  SkeletonText,
  SkeletonAvatar,
  SkeletonButton,
  SkeletonInput,
  SkeletonCard,
  SkeletonListItem,
  SkeletonTableRow,
  SkeletonTable,
  SkeletonStats,
  SkeletonStatsGrid,
} from './skeleton';

// Breadcrumb navigation
export {
  Breadcrumb,
  BreadcrumbList,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbPage,
  BreadcrumbSeparator,
  BreadcrumbEllipsis,
  BreadcrumbNav,
  type BreadcrumbItemData,
} from './breadcrumb';

// Alert dialog for confirmations
export {
  AlertDialog,
  AlertDialogPortal,
  AlertDialogOverlay,
  AlertDialogTrigger,
  AlertDialogContent,
  AlertDialogHeader,
  AlertDialogFooter,
  AlertDialogTitle,
  AlertDialogDescription,
  AlertDialogAction,
  AlertDialogCancel,
  DestructiveConfirmDialog,
} from './alert-dialog';
