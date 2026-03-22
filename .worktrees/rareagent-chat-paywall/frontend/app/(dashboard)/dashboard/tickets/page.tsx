'use client';

import { useState, useEffect, useCallback, useMemo, useDeferredValue, useRef } from 'react';
import { useSession } from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { Plus, Search, Filter, Loader2, RefreshCw, X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { EmptyTickets, EmptyState } from '@/components/ui/empty-state';
import { useToast } from '@/components/ui/use-toast';
import { CreateTicketDialog } from '@/components/tickets/create-ticket-dialog';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

interface Ticket {
  id: string;
  title: string;
  status: string;
  priority: string;
  assignee?: {
    name: string;
    avatar?: string;
  };
  created_at: string;
}

const statusLabels: Record<string, string> = {
  OPEN: 'Open',
  IN_PROGRESS: 'In Progress',
  IN_REVIEW: 'In Review',
  DONE: 'Done',
};

const priorityColors: Record<string, "default" | "destructive" | "outline" | "secondary"> = {
  HIGH: 'destructive',
  MEDIUM: 'secondary',
  LOW: 'outline',
};

export default function TicketsPage() {
  const { data: session, status } = useSession();
  const router = useRouter();
  const { toast } = useToast();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const deferredSearchQuery = useDeferredValue(searchQuery);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [hasLoadError, setHasLoadError] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const searchInputRef = useRef<HTMLInputElement | null>(null);

  const fetchTickets = useCallback(async (options?: { silent?: boolean }) => {
    const silent = options?.silent ?? false;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 10000);

    try {
      if (silent) {
        setIsRefreshing(true);
      } else {
        setLoading(true);
      }
      setHasLoadError(false);

      const headers: HeadersInit = {
        'Content-Type': 'application/json',
      };

      if (session?.accessToken) {
        headers['Authorization'] = `Bearer ${session.accessToken}`;
      }

      const response = await fetch('/api/v1/tickets?page=1&limit=50', {
        headers,
        signal: controller.signal,
      });

      if (!response.ok) {
        if (response.status === 403) {
          setTickets([]);
          return;
        }

        let detail = 'Failed to fetch tickets';
        try {
          const errorJson = await response.json() as { detail?: string; message?: string };
          detail = errorJson.detail || errorJson.message || detail;
        } catch {
          // keep default message when backend response is not JSON
        }

        throw new Error(detail);
      }

      const data = await response.json() as { tickets?: Ticket[] };
      setTickets(data.tickets ?? []);
    } catch (error) {
      setHasLoadError(true);
      const description = error instanceof DOMException && error.name === 'AbortError'
        ? 'Ticket loading timed out. Check your connection and retry.'
        : error instanceof Error
          ? error.message
          : 'Failed to load tickets. Please try again.';

      toast({
        title: 'Error',
        description,
        variant: 'destructive',
      });
      console.error(error);
    } finally {
      window.clearTimeout(timeout);
      if (silent) {
        setIsRefreshing(false);
      } else {
        setLoading(false);
      }
    }
  }, [session, toast]);

  useEffect(() => {
    if (session?.accessToken) {
      void fetchTickets();
    } else if (status === 'authenticated') {
      setLoading(false);
    }
  }, [session, status, fetchTickets]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const isTypingField = !!target && (
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.isContentEditable
      );

      if (event.key === '/' && !isTypingField) {
        event.preventDefault();
        searchInputRef.current?.focus();
      }

      if (event.key === 'Escape' && event.shiftKey && (searchQuery.trim().length > 0 || statusFilter !== 'all')) {
        event.preventDefault();
        setSearchQuery('');
        setStatusFilter('all');
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [searchQuery, statusFilter]);

  const activeFiltersCount = (searchQuery.trim().length > 0 ? 1 : 0) + (statusFilter !== 'all' ? 1 : 0);

  const filteredTickets = useMemo(() => {
    const q = deferredSearchQuery.trim().toLowerCase();
    return tickets.filter((ticket) => {
      const matchesSearch =
        q.length === 0 ||
        ticket.title.toLowerCase().includes(q) ||
        ticket.id.toLowerCase().includes(q);
      const matchesStatus = statusFilter === 'all' || ticket.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [tickets, deferredSearchQuery, statusFilter]);

  if (loading) {
    return (
      <div className="flex min-h-[400px] items-center justify-center" role="status" aria-live="polite">
        <div className="flex items-center gap-2 text-muted-foreground">
          <Loader2 className="h-8 w-8 animate-spin" aria-hidden="true" />
          <span className="text-sm">Loading tickets…</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Tickets</h1>
          <p className="text-muted-foreground">
            Manage and track your team&apos;s tickets.
          </p>
        </div>
        <Button onClick={() => setCreateDialogOpen(true)}>
          <Plus className="mr-2 h-4 w-4" />
          Create Ticket
        </Button>
      </div>

      <div className="space-y-2">
        <div className="flex items-center justify-between gap-2">
          <p className="text-sm text-muted-foreground" aria-live="polite">
            Showing {filteredTickets.length} of {tickets.length} tickets
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => { void fetchTickets({ silent: true }); }}
              disabled={isRefreshing}
              aria-label="Refresh tickets"
            >
              {isRefreshing ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <RefreshCw className="mr-2 h-4 w-4" aria-hidden="true" />
              )}
              Refresh
            </Button>
            {activeFiltersCount > 0 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setSearchQuery('');
                  setStatusFilter('all');
                }}
              >
                Clear all filters ({activeFiltersCount})
              </Button>
            )}
          </div>
        </div>
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 space-y-1">
          <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            ref={searchInputRef}
            placeholder="Search tickets… (Esc to clear, / to focus)"
            className="pl-8 pr-16"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape' && searchQuery.length > 0) {
                setSearchQuery('');
              }
            }}
            aria-label="Search tickets by title or ID"
            aria-keyshortcuts="/,Escape,Shift+Escape"
          />
          {searchQuery.trim().length > 0 && (
            <Button
              variant="ghost"
              size="sm"
              className="absolute right-1 top-1 h-8 px-2"
              onClick={() => setSearchQuery('')}
              aria-label="Clear search"
            >
              <X className="h-4 w-4" />
            </Button>
          )}
          <p className="text-xs text-muted-foreground">Tip: <kbd className="rounded border px-1">/</kbd> focus, <kbd className="rounded border px-1">Esc</kbd> clear search, <kbd className="rounded border px-1">Shift</kbd>+<kbd className="rounded border px-1">Esc</kbd> clear all filters.</p>
        </div>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-full sm:w-[180px]" aria-label="Filter tickets by status">
            <Filter className="mr-2 h-4 w-4" />
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Statuses</SelectItem>
            <SelectItem value="OPEN">Open</SelectItem>
            <SelectItem value="IN_PROGRESS">In Progress</SelectItem>
            <SelectItem value="IN_REVIEW">In Review</SelectItem>
            <SelectItem value="DONE">Done</SelectItem>
          </SelectContent>
        </Select>
      </div>
      </div>

      {hasLoadError ? (
        <EmptyState
          title="Couldn’t load tickets"
          description="We hit a temporary issue fetching your tickets."
          icon={RefreshCw}
          action={{ label: 'Retry', onClick: () => { void fetchTickets(); } }}
        />
      ) : tickets.length === 0 ? (
        <EmptyTickets onCreateTicket={() => setCreateDialogOpen(true)} />
      ) : filteredTickets.length === 0 ? (
        <EmptyState
          title="No results found"
          description={`No tickets match your current ${activeFiltersCount} filter${activeFiltersCount === 1 ? '' : 's'}.`}
          icon={Search}
          action={{ label: "Clear Filters", onClick: () => { setSearchQuery(''); setStatusFilter('all'); } }}
        />
      ) : (
        <Card>
          <CardContent className="p-0">
            <div 
              className="divide-y" 
              role="region" 
              aria-label="Tickets List"
              data-testid="tickets-list"
            >
              {filteredTickets.map((ticket) => (
                <div
                  key={ticket.id}
                  className="flex items-center justify-between p-4 hover:bg-muted/50 transition-colors cursor-pointer"
                  onClick={() => router.push(`/dashboard/tickets/${ticket.id}`)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      router.push(`/dashboard/tickets/${ticket.id}`);
                    }
                  }}
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-muted-foreground">
                        {ticket.id}
                      </span>
                      <Badge variant={priorityColors[ticket.priority] || 'secondary'}>
                        {ticket.priority}
                      </Badge>
                    </div>
                    <p className="font-medium hover:underline">{ticket.title}</p>
                    <p className="text-sm text-muted-foreground">
                      {ticket.assignee ? `Assigned to ${ticket.assignee.name}` : 'Unassigned'}
                    </p>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-sm text-muted-foreground">
                        {new Date(ticket.created_at).toLocaleDateString()}
                    </span>
                    <Badge variant="outline">
                      {statusLabels[ticket.status] || ticket.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      <CreateTicketDialog
        open={createDialogOpen}
        onOpenChange={setCreateDialogOpen}
        onTicketCreated={fetchTickets}
      />
    </div>
  );
}
