import Link from 'next/link';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  ArrowRight,
  Bot,
  Zap,
  BarChart3,
  GitBranch,
  Shield,
  Users,
  Workflow,
  Bell,
  Clock,
  Target,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';

const features = [
  {
    icon: Bot,
    title: 'AI-Powered Ticket Triage',
    description:
      'Our advanced AI automatically categorizes, prioritizes, and routes tickets based on content analysis, historical patterns, and team workload.',
    benefits: [
      'Automatic priority assignment based on urgency signals',
      'Smart categorization using NLP',
      'Learns from your team&apos;s decisions',
      'Reduces manual triage by 80%',
    ],
  },
  {
    icon: Target,
    title: 'Intelligent Auto-Assignment',
    description:
      'Automatically assign tickets to the right team member based on expertise, availability, and workload balance.',
    benefits: [
      'Skill-based routing',
      'Workload balancing across team',
      'Availability awareness',
      'Escalation rules for critical issues',
    ],
  },
  {
    icon: Workflow,
    title: 'Custom Workflow Automation',
    description:
      'Create powerful automation rules without code. Trigger actions based on ticket events, schedules, or conditions.',
    benefits: [
      'Visual workflow builder',
      'Conditional logic support',
      'Scheduled automations',
      'Integration with external tools',
    ],
  },
  {
    icon: BarChart3,
    title: 'Advanced Analytics',
    description:
      'Get deep insights into team performance, bottlenecks, and trends with customizable dashboards and reports.',
    benefits: [
      'Real-time performance dashboards',
      'Predictive delivery estimates',
      'Team velocity tracking',
      'Custom report builder',
    ],
  },
  {
    icon: GitBranch,
    title: 'Git Integration',
    description:
      'Seamlessly connect your repositories. Auto-link commits, PRs, and deployments to Jira tickets.',
    benefits: [
      'Automatic commit linking',
      'PR status sync',
      'Deployment tracking',
      'Branch naming conventions',
    ],
  },
  {
    icon: Bell,
    title: 'Smart Notifications',
    description:
      'Stay informed without the noise. AI-powered notification filtering ensures you only see what matters.',
    benefits: [
      'Noise reduction algorithms',
      'Custom notification rules',
      'Digest summaries',
      'Multi-channel delivery',
    ],
  },
];

const integrations = [
  { name: 'Slack', logo: '/integrations/slack.svg' },
  { name: 'GitHub', logo: '/integrations/github.svg' },
  { name: 'GitLab', logo: '/integrations/gitlab.svg' },
  { name: 'Microsoft Teams', logo: '/integrations/teams.svg' },
  { name: 'PagerDuty', logo: '/integrations/pagerduty.svg' },
  { name: 'Datadog', logo: '/integrations/datadog.svg' },
];

export default function FeaturesPage() {
  return (
    <>
      {/* Hero */}
      <section className="py-24 md:py-32 bg-gradient-to-b from-primary/5 to-background">
        <div className="container">
          <div className="mx-auto max-w-3xl text-center">
            <Badge variant="outline" className="mb-4">
              Features
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl">
              Everything you need to
              <span className="gradient-text block">automate Jira</span>
            </h1>
            <p className="mt-6 text-lg text-muted-foreground">
              JiraFlow combines AI intelligence with powerful automation to transform
              how your team manages tickets. Save hours every week and ship faster.
            </p>
            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="xl" asChild>
                <Link href="/register">
                  Start Free Trial
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
              <Button size="xl" variant="outline" asChild>
                <Link href="/demo">Request Demo</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-24 md:py-32">
        <div className="container">
          <div className="space-y-24">
            {features.map((feature, index) => (
              <div
                key={feature.title}
                className={`grid gap-12 lg:grid-cols-2 items-center ${
                  index % 2 === 1 ? 'lg:grid-flow-dense' : ''
                }`}
              >
                <div className={index % 2 === 1 ? 'lg:col-start-2' : ''}>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mb-6">
                    <feature.icon className="h-6 w-6" />
                  </div>
                  <h2 className="text-3xl font-bold tracking-tight">
                    {feature.title}
                  </h2>
                  <p className="mt-4 text-lg text-muted-foreground">
                    {feature.description}
                  </p>
                  <ul className="mt-6 space-y-3">
                    {feature.benefits.map((benefit) => (
                      <li key={benefit} className="flex items-center gap-3">
                        <CheckCircle2 className="h-5 w-5 text-green-500 flex-shrink-0" />
                        <span>{benefit}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div
                  className={`rounded-xl border bg-muted/30 p-8 aspect-video flex items-center justify-center ${
                    index % 2 === 1 ? 'lg:col-start-1' : ''
                  }`}
                >
                  <div className="text-center text-muted-foreground">
                    <feature.icon className="h-16 w-16 mx-auto mb-4 opacity-50" />
                    <p>Feature Screenshot</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Security Section */}
      <section className="py-24 md:py-32 border-t bg-muted/30">
        <div className="container">
          <div className="mx-auto max-w-3xl text-center mb-16">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary mx-auto mb-6">
              <Shield className="h-6 w-6" />
            </div>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Enterprise-grade security
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Your data security is our top priority. JiraFlow is built with
              security-first architecture and compliant with industry standards.
            </p>
          </div>

          <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-4">
            {[
              { title: 'SOC 2 Type II', description: 'Certified compliant' },
              { title: 'GDPR Compliant', description: 'EU data protection' },
              { title: '256-bit Encryption', description: 'At rest and in transit' },
              { title: '99.99% Uptime', description: 'SLA guaranteed' },
            ].map((item) => (
              <div key={item.title} className="text-center p-6 rounded-lg border bg-background">
                <CheckCircle2 className="h-8 w-8 text-green-500 mx-auto mb-4" />
                <h3 className="font-semibold">{item.title}</h3>
                <p className="text-sm text-muted-foreground">{item.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Integrations */}
      <section className="py-24 md:py-32 border-t">
        <div className="container">
          <div className="mx-auto max-w-3xl text-center mb-16">
            <Badge variant="outline" className="mb-4">
              Integrations
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Works with your favorite tools
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Connect JiraFlow with the tools your team already uses. No complex
              setup required.
            </p>
          </div>

          <div className="flex flex-wrap justify-center gap-8">
            {integrations.map((integration) => (
              <div
                key={integration.name}
                className="flex flex-col items-center gap-2 p-6 rounded-lg border bg-background hover:border-primary/50 transition-colors"
              >
                <div className="h-12 w-12 rounded-lg bg-muted flex items-center justify-center">
                  <Sparkles className="h-6 w-6 text-muted-foreground" />
                </div>
                <span className="text-sm font-medium">{integration.name}</span>
              </div>
            ))}
          </div>

          <div className="mt-12 text-center">
            <Button variant="outline" asChild>
              <Link href="/integrations">View all integrations</Link>
            </Button>
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 md:py-32 border-t bg-muted/30">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Ready to automate your workflow?
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Join thousands of teams already saving hours every week with JiraFlow.
            </p>
            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="xl" asChild>
                <Link href="/register">
                  Start Free Trial
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
              <Button size="xl" variant="outline" asChild>
                <Link href="/pricing">View Pricing</Link>
              </Button>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
