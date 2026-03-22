'use client';

import { useState, useEffect } from 'react';
import {
  Brain,
  CheckCircle2,
  XCircle,
  Clock,
  AlertTriangle,
  TrendingUp,
  Filter,
  RefreshCw,
  ChevronDown,
  ChevronRight,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';

interface TriageDecision {
  id: string;
  ticketId: string;
  ticketTitle: string;
  overallScore: number;
  complexity: 'low' | 'medium' | 'high';
  automationReady: boolean;
  recommendations: string[];
  decidedAt: string;
  status: 'pending' | 'accepted' | 'rejected' | 'modified';
}

interface TriageStats {
  total: number;
  accepted: number;
  rejected: number;
  pending: number;
  avgScore: number;
  automationRate: number;
}

// Mock data - in production, fetch from API
const mockDecisions: TriageDecision[] = [
  {
    id: '1',
    ticketId: 'PROJ-1234',
    ticketTitle: 'Fix authentication redirect issue',
    overallScore: 0.92,
    complexity: 'low',
    automationReady: true,
    recommendations: ['Add unit tests', 'Update documentation'],
    decidedAt: '2024-01-31T10:30:00Z',
    status: 'accepted',
  },
  {
    id: '2',
    ticketId: 'PROJ-1235',
    ticketTitle: 'Refactor database connection pooling',
    overallScore: 0.45,
    complexity: 'high',
    automationReady: false,
    recommendations: ['Requires manual review', 'Consider splitting into subtasks'],
    decidedAt: '2024-01-31T09:15:00Z',
    status: 'pending',
  },
  {
    id: '3',
    ticketId: 'PROJ-1236',
    ticketTitle: 'Update API documentation',
    overallScore: 0.88,
    complexity: 'low',
    automationReady: true,
    recommendations: ['Auto-generate from OpenAPI spec'],
    decidedAt: '2024-01-31T08:00:00Z',
    status: 'accepted',
  },
  {
    id: '4',
    ticketId: 'PROJ-1237',
    ticketTitle: 'Add dark mode support',
    overallScore: 0.65,
    complexity: 'medium',
    automationReady: true,
    recommendations: ['Use CSS variables', 'Test accessibility'],
    decidedAt: '2024-01-30T16:45:00Z',
    status: 'modified',
  },
];

const mockStats: TriageStats = {
  total: 156,
  accepted: 89,
  rejected: 12,
  pending: 55,
  avgScore: 0.72,
  automationRate: 0.68,
};

const complexityColors = {
  low: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  medium: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
  high: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
};

const statusIcons = {
  pending: Clock,
  accepted: CheckCircle2,
  rejected: XCircle,
  modified: AlertTriangle,
};

const statusColors = {
  pending: 'text-yellow-500',
  accepted: 'text-green-500',
  rejected: 'text-red-500',
  modified: 'text-blue-500',
};

export function TriageViewer() {
  const [decisions, setDecisions] = useState<TriageDecision[]>(mockDecisions);
  const [stats, setStats] = useState<TriageStats>(mockStats);
  const [filter, setFilter] = useState<string>('all');
  const [isLoading, setIsLoading] = useState(false);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const filteredDecisions = decisions.filter((d) => {
    if (filter === 'all') return true;
    return d.status === filter;
  });

  const handleRefresh = async () => {
    setIsLoading(true);
    // In production, fetch from API
    await new Promise((resolve) => setTimeout(resolve, 1000));
    setIsLoading(false);
  };

  const handleStatusChange = async (id: string, newStatus: TriageDecision['status']) => {
    setDecisions((prev) =>
      prev.map((d) => (d.id === id ? { ...d, status: newStatus } : d))
    );
    // In production, update via API
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2">
            <Brain className="h-6 w-6 text-primary" />
            Triage Decisions
          </h2>
          <p className="text-muted-foreground">
            Review and manage AI triage decisions for your tickets
          </p>
        </div>
        <div className="flex gap-3">
          <Select value={filter} onValueChange={setFilter}>
            <SelectTrigger className="w-[140px]">
              <Filter className="h-4 w-4 mr-2" />
              <SelectValue placeholder="Filter" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All</SelectItem>
              <SelectItem value="pending">Pending</SelectItem>
              <SelectItem value="accepted">Accepted</SelectItem>
              <SelectItem value="rejected">Rejected</SelectItem>
              <SelectItem value="modified">Modified</SelectItem>
            </SelectContent>
          </Select>
          <Button variant="outline" onClick={handleRefresh} disabled={isLoading}>
            <RefreshCw className={`h-4 w-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
            Refresh
          </Button>
        </div>
      </div>

      {/* Stats Overview */}
      <div className="grid gap-4 md:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Triaged</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
            <p className="text-xs text-muted-foreground">This month</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Acceptance Rate</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {((stats.accepted / stats.total) * 100).toFixed(0)}%
            </div>
            <Progress value={(stats.accepted / stats.total) * 100} className="mt-2 h-2" />
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Avg Score</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{(stats.avgScore * 100).toFixed(0)}%</div>
            <p className="text-xs text-muted-foreground">Confidence level</p>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Automation Ready</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-primary">
              {(stats.automationRate * 100).toFixed(0)}%
            </div>
            <p className="text-xs text-muted-foreground">Can be automated</p>
          </CardContent>
        </Card>
      </div>

      {/* Decisions Table */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Decisions</CardTitle>
          <CardDescription>
            {filteredDecisions.length} decision{filteredDecisions.length !== 1 ? 's' : ''} found
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-[50px]"></TableHead>
                <TableHead>Ticket</TableHead>
                <TableHead>Score</TableHead>
                <TableHead>Complexity</TableHead>
                <TableHead>Automation</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Date</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredDecisions.map((decision) => {
                const StatusIcon = statusIcons[decision.status];
                const isExpanded = expandedId === decision.id;
                
                return (
                  <Collapsible
                    key={decision.id}
                    open={isExpanded}
                    onOpenChange={(open) => setExpandedId(open ? decision.id : null)}
                    asChild
                  >
                    <>
                      <TableRow className="cursor-pointer hover:bg-muted/50">
                        <TableCell>
                          <CollapsibleTrigger asChild>
                            <Button variant="ghost" size="sm" className="h-8 w-8 p-0">
                              {isExpanded ? (
                                <ChevronDown className="h-4 w-4" />
                              ) : (
                                <ChevronRight className="h-4 w-4" />
                              )}
                            </Button>
                          </CollapsibleTrigger>
                        </TableCell>
                        <TableCell>
                          <div>
                            <span className="font-mono text-xs text-muted-foreground">
                              {decision.ticketId}
                            </span>
                            <p className="font-medium truncate max-w-[200px]">
                              {decision.ticketTitle}
                            </p>
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="flex items-center gap-2">
                            <Progress
                              value={decision.overallScore * 100}
                              className="h-2 w-16"
                            />
                            <span className="text-sm font-medium">
                              {(decision.overallScore * 100).toFixed(0)}%
                            </span>
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge className={complexityColors[decision.complexity]}>
                            {decision.complexity}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          {decision.automationReady ? (
                            <Badge variant="outline" className="text-green-600">
                              <CheckCircle2 className="h-3 w-3 mr-1" />
                              Ready
                            </Badge>
                          ) : (
                            <Badge variant="outline" className="text-gray-600">
                              <XCircle className="h-3 w-3 mr-1" />
                              Manual
                            </Badge>
                          )}
                        </TableCell>
                        <TableCell>
                          <div className={`flex items-center gap-1 ${statusColors[decision.status]}`}>
                            <StatusIcon className="h-4 w-4" />
                            <span className="capitalize">{decision.status}</span>
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {new Date(decision.decidedAt).toLocaleDateString()}
                        </TableCell>
                        <TableCell className="text-right">
                          {decision.status === 'pending' && (
                            <div className="flex gap-1 justify-end">
                              <Button
                                size="sm"
                                variant="ghost"
                                className="text-green-600 hover:text-green-700"
                                onClick={() => handleStatusChange(decision.id, 'accepted')}
                              >
                                Accept
                              </Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                className="text-red-600 hover:text-red-700"
                                onClick={() => handleStatusChange(decision.id, 'rejected')}
                              >
                                Reject
                              </Button>
                            </div>
                          )}
                        </TableCell>
                      </TableRow>
                      <CollapsibleContent asChild>
                        <TableRow>
                          <TableCell colSpan={8} className="bg-muted/30">
                            <div className="p-4 space-y-3">
                              <h4 className="font-medium">Recommendations</h4>
                              <ul className="list-disc list-inside space-y-1">
                                {decision.recommendations.map((rec, i) => (
                                  <li key={i} className="text-sm text-muted-foreground">
                                    {rec}
                                  </li>
                                ))}
                              </ul>
                              <div className="flex gap-2 pt-2">
                                <Button size="sm" variant="outline">
                                  View Ticket
                                </Button>
                                <Button size="sm" variant="outline">
                                  Dispatch Agent
                                </Button>
                              </div>
                            </div>
                          </TableCell>
                        </TableRow>
                      </CollapsibleContent>
                    </>
                  </Collapsible>
                );
              })}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

export default TriageViewer;
