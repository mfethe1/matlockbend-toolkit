'use client';

import { useState } from 'react';
import { useSession } from 'next-auth/react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Loader2 } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useToast } from '@/components/ui/use-toast';

const ticketSchema = z.object({
  title: z.string().trim().min(5, 'Title must be at least 5 characters'),
  description: z.string().trim().min(20, 'Description must be at least 20 characters'),
  priority: z.enum(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']),
  source: z.enum(['manual', 'github']).default('manual'),
  github_repo: z.string().trim().optional(),
});

type TicketFormData = z.infer<typeof ticketSchema>;

interface CreateTicketDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onTicketCreated?: () => void;
}

export function CreateTicketDialog({
  open,
  onOpenChange,
  onTicketCreated,
}: CreateTicketDialogProps) {
  const { data: session } = useSession();
  const { toast } = useToast();
  const [isLoading, setIsLoading] = useState(false);
  const [source, setSource] = useState<'manual' | 'github'>('manual');

  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm<TicketFormData>({
    resolver: zodResolver(ticketSchema),
    defaultValues: {
      priority: 'MEDIUM',
      source: 'manual',
    },
  });

  const titleValue = watch('title') || '';
  const descriptionValue = watch('description') || '';

  const onSubmit = async (data: TicketFormData) => {
    setIsLoading(true);

    try {
      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };

      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const response = await fetch('/api/v1/tickets', {
        method: 'POST',
        headers,
        body: JSON.stringify({
          title: data.title.trim(),
          description: data.description.trim(),
          priority: data.priority.toLowerCase(),
          source: data.source,
          github_repo: data.github_repo?.trim() || null,
          issue_type: 'task',
        }),
      });

      if (!response.ok) {
        let message = `Failed to create ticket (${response.status})`;
        try {
          const error = await response.json();
          message = error?.detail || error?.message || message;
        } catch {
          // Keep fallback message when backend returns non-JSON payloads
        }
        throw new Error(message);
      }

      toast({
        title: 'Ticket created',
        description: 'Your ticket has been created and will be triaged automatically.',
      });

      reset();
      onOpenChange(false);
      onTicketCreated?.();
    } catch (error) {
      toast({
        title: 'Error',
        description: error instanceof Error ? error.message : 'Failed to create ticket',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle>Create New Ticket</DialogTitle>
          <DialogDescription>
            Create a ticket manually or import from GitHub Issues. The AI will automatically triage and suggest actions.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label>Source</Label>
            <Select
              value={source}
              onValueChange={(value: 'manual' | 'github') => {
                setSource(value);
                setValue('source', value);
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select source" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="manual">Manual Entry</SelectItem>
                <SelectItem value="github">GitHub Issue</SelectItem>
              </SelectContent>
            </Select>
          </div>

          {source === 'github' && (
            <div className="space-y-2">
              <Label htmlFor="github_repo">GitHub Repository</Label>
              <Input
                id="github_repo"
                placeholder="owner/repo"
                {...register('github_repo')}
              />
              <p className="text-xs text-muted-foreground">
                Enter the repository in owner/repo format (e.g., microsoft/vscode)
              </p>
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="title">Title</Label>
            <Input
              id="title"
              placeholder="Brief description of the issue"
              {...register('title')}
            />
            <div className="flex items-center justify-between">
              {errors.title ? (
                <p className="text-sm text-destructive">{errors.title.message}</p>
              ) : (
                <p className="text-xs text-muted-foreground">Minimum 5 characters</p>
              )}
              <p className="text-xs text-muted-foreground">{titleValue.trim().length} chars</p>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <Textarea
              id="description"
              placeholder="Detailed description including:&#10;- Steps to reproduce&#10;- Expected behavior&#10;- Actual behavior&#10;- Relevant code or file paths"
              rows={6}
              {...register('description')}
            />
            <div className="flex items-center justify-between">
              {errors.description ? (
                <p className="text-sm text-destructive">{errors.description.message}</p>
              ) : (
                <p className="text-xs text-muted-foreground">Minimum 20 characters</p>
              )}
              <p className="text-xs text-muted-foreground">{descriptionValue.trim().length} chars</p>
            </div>
          </div>

          <div className="space-y-2">
            <Label>Priority</Label>
            <Select
              defaultValue="MEDIUM"
              onValueChange={(value) => setValue('priority', value as TicketFormData['priority'])}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select priority" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="LOW">Low</SelectItem>
                <SelectItem value="MEDIUM">Medium</SelectItem>
                <SelectItem value="HIGH">High</SelectItem>
                <SelectItem value="CRITICAL">Critical</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Create Ticket
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
