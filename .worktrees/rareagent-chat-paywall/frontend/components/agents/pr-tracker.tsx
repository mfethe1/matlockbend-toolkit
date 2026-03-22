'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  GitPullRequest,
  GitMerge,
  Clock,
  CheckCircle2,
  XCircle,
  Loader2,
  ExternalLink,
  Play,
  Pause,
  RotateCcw,
  Code2,
  FileCode,
  TestTube,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';
import { ScrollArea } from '@/components/ui/scroll-area';

interface AgentRun {
  id: string;
  ticketId: string;
  ticketTitle: string;
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled';
  stage: 'analyzing' | 'coding' | 'testing' | 'creating_pr' | 'done';
  progress: number;
  prUrl?: string;
  prNumber?: number;
  repository: string;
  branch: string;
  filesChanged: number;
  linesAdded: number;
  linesRemoved: number;
  startedAt: string;
  completedAt?: string;
  duration?: number;
  error?: string;
  logs: string[];
}

// Mock data
const mockRuns: AgentRun[] = [
  {
    id: 'run-1',
    ticketId: 'PROJ-1234',
    ticketTitle: 'Fix authentication redirect issue',
    status: 'completed',
    stage: 'done',
    progress: 100,
    prUrl: 'https://github.com/org/repo/pull/123',
    prNumber: 123,
    repository: 'org/repo',
    branch: 'fix/auth-redirect-PROJ-1234',
    filesChanged: 3,
    linesAdded: 45,
    linesRemoved: 12,
    startedAt: '2024-01-31T10:00:00Z',
    completedAt: '2024-01-31T10:15:00Z',
    duration: 900,
    logs: [
      '✓ Analyzing ticket requirements',
      '✓ Identified affected files: auth.ts, middleware.ts',
      '✓ Generated fix for redirect logic',
      '✓ Added unit tests',
      '✓ Created PR #123',
    ],
  },
  {
    id: 'run-2',
    ticketId: 'PROJ-1235',
    ticketTitle: 'Add dark mode support',
    status: 'running',
    stage: 'coding',
    progress: 45,
    repository: 'org/frontend',
    branch: 'feat/dark-mode-PROJ-1235',
    filesChanged: 8,
    linesAdded: 234,
    linesRemoved: 15,
    startedAt: '2024-01-31T10:30:00Z',
    logs: [
      '✓ Analyzing ticket requirements',
      '✓ Scanning codebase for theme references',
      '→ Implementing CSS variables...',
    ],
  },
  {
    id: 'run-3',
    ticketId: 'PROJ-1236',
    ticketTitle: 'Update API documentation',
    status: 'queued',
    stage: 'analyzing',
    progress: 0,
    repository: 'org/docs',
    branch: 'docs/api-update-PROJ-1236',
    filesChanged: 0,
    linesAdded: 0,
    linesRemoved: 0,
    startedAt: '2024-01-31T10:45:00Z',
    logs: ['Waiting in queue...'],
  },
  {
    id: 'run-4',
    ticketId: 'PROJ-1237',
    ticketTitle: 'Refactor database queries',
    status: 'failed',
    stage: 'testing',
    progress: 75,
    repository: 'org/backend',
    branch: 'refactor/db-queries-PROJ-1237',
    filesChanged: 5,
    linesAdded: 89,
    linesRemoved: 156,
    startedAt: '2024-01-31T09:00:00Z',
    completedAt: '2024-01-31T09:25:00Z',
    duration: 1500,
    error: 'Test failure: DatabaseConnectionTest.testPooling failed',
    logs: [
      '✓ Analyzing ticket requirements',
      '✓ Refactored query patterns',
      '✓ Updated connection pooling',
      '✗ Tests failed: DatabaseConnectionTest',
    ],
  },
];

const stageLabels = {
  analyzing: 'Analyzing',
  coding: 'Coding',
  testing: 'Testing',
  creating_pr: 'Creating PR',
  done: 'Done',
};

const stageIcons = {
  analyzing: Code2,
  coding: FileCode,
  testing: TestTube,
  creating_pr: GitPullRequest,
  done: CheckCircle2,
};

const statusColors = {
  queued: 'bg-gray-100 text-gray-800',
  running: 'bg-blue-100 text-blue-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
  cancelled: 'bg-yellow-100 text-yellow-800',
};

function formatDuration(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}m ${secs}s`;
}

function AgentRunCard({ run }: { run: AgentRun }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const StageIcon = stageIcons[run.stage];

  return (
    <Card className={run.status === 'running' ? 'border-primary' : ''}>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Avatar className="h-10 w-10">
              <AvatarImage src="/agent-avatar.png" />
              <AvatarFallback className="bg-primary/10">
                <Code2 className="h-5 w-5 text-primary" />
              </AvatarFallback>
            </Avatar>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm text-muted-foreground">
                  {run.ticketId}
                </span>
                <Badge className={statusColors[run.status]}>
                  {run.status}
                </Badge>
              </div>
              <CardTitle className="text-base">{run.ticketTitle}</CardTitle>
            </div>
          </div>
          {run.prUrl && (
            <Button variant="outline" size="sm" asChild>
              <Link href={run.prUrl} target="_blank">
                <GitPullRequest className="h-4 w-4 mr-1" />
                #{run.prNumber}
                <ExternalLink className="h-3 w-3 ml-1" />
              </Link>
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Progress */}
        {run.status === 'running' && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <div className="flex items-center gap-2">
                <StageIcon className="h-4 w-4 text-primary animate-pulse" />
                <span>{stageLabels[run.stage]}</span>
              </div>
              <span className="text-muted-foreground">{run.progress}%</span>
            </div>
            <Progress value={run.progress} className="h-2" />
          </div>
        )}

        {/* Stats */}
        <div className="flex flex-wrap gap-4 text-sm">
          <div className="flex items-center gap-1">
            <FileCode className="h-4 w-4 text-muted-foreground" />
            <span>{run.filesChanged} files</span>
          </div>
          <div className="flex items-center gap-1 text-green-600">
            <span>+{run.linesAdded}</span>
          </div>
          <div className="flex items-center gap-1 text-red-600">
            <span>-{run.linesRemoved}</span>
          </div>
          {run.duration && (
            <div className="flex items-center gap-1 text-muted-foreground">
              <Clock className="h-4 w-4" />
              <span>{formatDuration(run.duration)}</span>
            </div>
          )}
        </div>

        {/* Error */}
        {run.error && (
          <div className="p-3 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800">
            <p className="text-sm text-red-600 dark:text-red-400">{run.error}</p>
          </div>
        )}

        {/* Logs */}
        <div className="space-y-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setIsExpanded(!isExpanded)}
            className="text-muted-foreground"
          >
            {isExpanded ? 'Hide' : 'Show'} Logs
          </Button>
          {isExpanded && (
            <ScrollArea className="h-32 rounded-md bg-muted/50 p-3">
              <pre className="text-xs font-mono">
                {run.logs.map((log, i) => (
                  <div key={i} className="py-0.5">
                    {log}
                  </div>
                ))}
              </pre>
            </ScrollArea>
          )}
        </div>

        {/* Actions */}
        <div className="flex gap-2 pt-2 border-t">
          {run.status === 'running' && (
            <Button size="sm" variant="outline">
              <Pause className="h-4 w-4 mr-1" />
              Pause
            </Button>
          )}
          {run.status === 'failed' && (
            <Button size="sm" variant="outline">
              <RotateCcw className="h-4 w-4 mr-1" />
              Retry
            </Button>
          )}
          {run.status === 'queued' && (
            <Button size="sm" variant="outline" className="text-red-600">
              <XCircle className="h-4 w-4 mr-1" />
              Cancel
            </Button>
          )}
          <Button size="sm" variant="ghost">
            View Details
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

export function PRTracker() {
  const [runs, setRuns] = useState<AgentRun[]>(mockRuns);
  const [activeTab, setActiveTab] = useState('all');

  const filteredRuns = runs.filter((run) => {
    if (activeTab === 'all') return true;
    if (activeTab === 'active') return ['queued', 'running'].includes(run.status);
    if (activeTab === 'completed') return run.status === 'completed';
    if (activeTab === 'failed') return run.status === 'failed';
    return true;
  });

  const stats = {
    total: runs.length,
    active: runs.filter((r) => ['queued', 'running'].includes(r.status)).length,
    completed: runs.filter((r) => r.status === 'completed').length,
    failed: runs.filter((r) => r.status === 'failed').length,
    prsCreated: runs.filter((r) => r.prUrl).length,
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold flex items-center gap-2">
            <GitPullRequest className="h-6 w-6 text-primary" />
            PR Generation Tracker
          </h2>
          <p className="text-muted-foreground">
            Monitor AI agent progress and generated pull requests
          </p>
        </div>
        <Button>
          <Play className="h-4 w-4 mr-2" />
          New Agent Run
        </Button>
      </div>

      {/* Stats */}
      <div className="grid gap-4 md:grid-cols-5">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Total Runs</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Active</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{stats.active}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Completed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{stats.completed}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Failed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats.failed}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">PRs Created</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-primary">{stats.prsCreated}</div>
          </CardContent>
        </Card>
      </div>

      {/* Tabs and List */}
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="all">All ({stats.total})</TabsTrigger>
          <TabsTrigger value="active">
            Active ({stats.active})
            {stats.active > 0 && (
              <Loader2 className="h-3 w-3 ml-1 animate-spin" />
            )}
          </TabsTrigger>
          <TabsTrigger value="completed">Completed ({stats.completed})</TabsTrigger>
          <TabsTrigger value="failed">Failed ({stats.failed})</TabsTrigger>
        </TabsList>

        <TabsContent value={activeTab} className="mt-6">
          <div className="grid gap-4 md:grid-cols-2">
            {filteredRuns.map((run) => (
              <AgentRunCard key={run.id} run={run} />
            ))}
          </div>
          {filteredRuns.length === 0 && (
            <div className="text-center py-12 text-muted-foreground">
              No agent runs found in this category
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default PRTracker;
