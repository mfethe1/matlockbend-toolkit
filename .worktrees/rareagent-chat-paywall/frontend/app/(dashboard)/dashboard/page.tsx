'use client';

import { useSession } from 'next-auth/react';
import Link from 'next/link';
import { useOnboarding } from '@/components/onboarding/use-onboarding';
import { OnboardingModal } from '@/components/onboarding/onboarding-modal';
import { DashboardSkeleton } from '@/components/ui/dashboard-skeleton';
import { Zap } from 'lucide-react';
import {
  ArrowUpRight,
  ArrowDownRight,
  Ticket,
  Clock,
  CheckCircle2,
  Users,
  TrendingUp,
  ArrowRight,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';

const stats = [
  {
    title: 'Total Tickets',
    value: '847',
    change: '+12%',
    trend: 'up',
    icon: Ticket,
    description: 'vs last month',
  },
  {
    title: 'Avg. Resolution Time',
    value: '2.4h',
    change: '-18%',
    trend: 'down',
    icon: Clock,
    description: 'vs last month',
  },
  {
    title: 'Resolved Today',
    value: '23',
    change: '+5%',
    trend: 'up',
    icon: CheckCircle2,
    description: 'vs yesterday',
  },
  {
    title: 'Team Members',
    value: '12',
    change: '+2',
    trend: 'up',
    icon: Users,
    description: 'this month',
  },
];

const recentTickets = [
  {
    id: 'PROJ-1234',
    title: 'Fix authentication redirect issue',
    priority: 'high',
    status: 'in_progress',
    assignee: 'Sarah Chen',
  },
  {
    id: 'PROJ-1233',
    title: 'Add dark mode support',
    priority: 'medium',
    status: 'todo',
    assignee: 'Mike Johnson',
  },
  {
    id: 'PROJ-1232',
    title: 'Update API documentation',
    priority: 'low',
    status: 'in_review',
    assignee: 'Emily Rodriguez',
  },
  {
    id: 'PROJ-1231',
    title: 'Performance optimization for dashboard',
    priority: 'high',
    status: 'todo',
    assignee: 'Unassigned',
  },
];

const priorityColors: Record<string, 'destructive' | 'warning' | 'secondary'> = {
  high: 'destructive',
  medium: 'warning',
  low: 'secondary',
};

const statusLabels = {
  todo: 'To Do',
  in_progress: 'In Progress',
  in_review: 'In Review',
  done: 'Done',
} as const;

export default function DashboardPage() {
  const { data: session, status } = useSession();
  const { state: onboardingState, isOpen: onboardingOpen, reopen: reopenOnboarding } = useOnboarding();

  // Show skeleton while session is loading
  if (status === 'loading') {
    return <DashboardSkeleton />;
  }

  return (
    <div className="space-y-8">
      {/* First-run onboarding modal */}
      {onboardingOpen && <OnboardingModal />}

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            Welcome back, {session?.user?.name?.split(' ')[0]}
          </h1>
          <p className="text-muted-foreground">
            Here&apos;s what&apos;s happening with your tickets today.
          </p>
        </div>
        <div className="flex gap-3">
          {onboardingState && !onboardingState.completed && (
            <Button variant="outline" size="sm" onClick={reopenOnboarding}>
              <Zap className="h-4 w-4 mr-1" />
              Getting started
            </Button>
          )}
          <Button asChild>
            <Link href="/dashboard/tickets">View Tickets</Link>
          </Button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.title}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                {stat.title}
              </CardTitle>
              <stat.icon className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stat.value}</div>
              <div className="flex items-center text-xs text-muted-foreground">
                {stat.trend === 'up' ? (
                  <ArrowUpRight className="h-4 w-4 text-green-500 mr-1" />
                ) : (
                  <ArrowDownRight className="h-4 w-4 text-green-500 mr-1" />
                )}
                <span className={stat.trend === 'up' ? 'text-green-500' : 'text-green-500'}>
                  {stat.change}
                </span>
                <span className="ml-1">{stat.description}</span>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-7">
        {/* Recent Tickets */}
        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle>Recent Tickets</CardTitle>
              <CardDescription>Latest tickets requiring attention</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/dashboard/tickets">
                View all
                <ArrowRight className="ml-1 h-4 w-4" />
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {recentTickets.map((ticket) => (
                <div
                  key={ticket.id}
                  className="flex items-center justify-between p-3 rounded-lg border hover:bg-muted/50 transition-colors"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-muted-foreground">
                        {ticket.id}
                      </span>
                      <Badge variant={priorityColors[ticket.priority]}>
                        {ticket.priority}
                      </Badge>
                    </div>
                    <p className="font-medium">{ticket.title}</p>
                    <p className="text-sm text-muted-foreground">
                      Assigned to {ticket.assignee}
                    </p>
                  </div>
                  <Badge variant="outline">
                    {statusLabels[ticket.status as keyof typeof statusLabels]}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Right Sidebar */}
        <div className="lg:col-span-3 space-y-6">
          {/* AI Triage Summary */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-primary" />
                AI Insights
              </CardTitle>
              <CardDescription>Automated analysis from today</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tickets auto-triaged</span>
                  <span className="font-medium">34</span>
                </div>
                <Progress value={85} className="h-2" />
                <p className="text-xs text-muted-foreground">
                  85% accuracy rate this week
                </p>
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Auto-assigned</span>
                  <span className="font-medium">28</span>
                </div>
                <Progress value={70} className="h-2" />
                <p className="text-xs text-muted-foreground">
                  70% of eligible tickets
                </p>
              </div>
              <div className="pt-2 border-t">
                <p className="text-sm text-muted-foreground">
                  <strong>Suggestion:</strong> 5 tickets could be merged based on
                  similar descriptions.
                </p>
                <Button variant="link" size="sm" className="p-0 h-auto mt-1" asChild>
                  <Link href="/dashboard/tickets">Review suggestions</Link>
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Usage */}
          <Card>
            <CardHeader>
              <CardTitle>Usage</CardTitle>
              <CardDescription>Your plan limits this month</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Tickets processed</span>
                  <span className="font-medium">847 / 1,000</span>
                </div>
                <Progress value={84.7} className="h-2" />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Team members</span>
                  <span className="font-medium">12 / 25</span>
                </div>
                <Progress value={48} className="h-2" />
              </div>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>Repositories</span>
                  <span className="font-medium">4 / 5</span>
                </div>
                <Progress value={80} className="h-2" />
              </div>
              <Button variant="outline" size="sm" className="w-full" asChild>
                <Link href="/dashboard/billing">Upgrade Plan</Link>
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
