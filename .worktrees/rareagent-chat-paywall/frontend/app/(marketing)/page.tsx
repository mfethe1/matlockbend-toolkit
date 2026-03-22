import Link from 'next/link';
import Script from 'next/script';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import {
  ArrowRight,
  Zap,
  Bot,
  BarChart3,
  Shield,
  Users,
  GitBranch,
  CheckCircle2,
  Star,
} from 'lucide-react';
import { MobileStickyCta } from './mobile-sticky-cta';
import { ChatAccessWall } from '@/components/rareagent/chat-access-wall';

const features = [
  {
    icon: Bot,
    title: 'AI-Powered Triage',
    description:
      'Automatically categorize, prioritize, and assign tickets using advanced machine learning models.',
  },
  {
    icon: Zap,
    title: 'Instant Automation',
    description:
      'Set up powerful workflows in minutes. No coding required. Connect to your existing tools.',
  },
  {
    icon: BarChart3,
    title: 'Smart Analytics',
    description:
      'Get actionable insights into team performance, bottlenecks, and prediction of delivery dates.',
  },
  {
    icon: GitBranch,
    title: 'Git Integration',
    description:
      'Link commits, PRs, and deployments to Jira tickets automatically. Full traceability.',
  },
  {
    icon: Shield,
    title: 'Enterprise Security',
    description:
      'SOC 2 compliant. SSO support. Data encryption at rest and in transit. Audit logs.',
  },
  {
    icon: Users,
    title: 'Team Collaboration',
    description:
      'Real-time updates, @mentions, and smart notifications to keep everyone in sync.',
  },
];

const testimonials = [
  {
    quote:
      "Finally, a tool that actually understands Jira context. It doesn't just move tickets; it understands dependencies and blockers.",
    author: 'Alex R.',
    role: 'Staff Engineer',
    company: 'Fintech Unicorn',
    avatar: '/avatars/alex.jpg',
  },
  {
    quote:
      "The automated triage rules saved our on-call rotation about 10 hours a week. It filters out the noise perfectly.",
    author: 'Jamie L.',
    role: 'DevOps Lead',
    company: 'SaaS Platform',
    avatar: '/avatars/jamie.jpg',
  },
  {
    quote:
      "I was skeptical about AI for Jira, but the 'Draft Response' feature for bug reports is a game changer for our support flow.",
    author: 'Casey M.',
    role: 'Product Manager',
    company: 'Enterprise Health',
    avatar: '/avatars/casey.jpg',
  },
];

const stats = [
  { value: '24/7', label: 'Automated Triage' },
  { value: '< 2min', label: 'Response Time' },
  { value: '100%', label: 'Jira Compatible' },
  { value: 'SOC 2', label: 'Security Ready' },
];

const logos = [
  'Modern Engineering Teams',
  'High-Growth Startups',
  'Enterprise Squads',
  'Agile Organizations',
];

const plans = [
  {
    name: 'Starter',
    price: '$99',
    period: '/month',
    description: 'For small teams getting started with automation',
    features: ['100 Tickets/mo', '3 Repositories', '5 Seats', 'Standard Support'],
    cta: 'Start Free Trial',
    href: '/register?plan=starter',
  },
  {
    name: 'Pro',
    price: '$199',
    period: '/month',
    description: 'For professional teams scaling their workflow',
    features: ['300 Tickets/mo', '5 Repositories', '10 Seats', 'Priority Support', 'Audit Logs'],
    cta: 'Start Free Trial',
    href: '/register?plan=pro',
    popular: true,
  },
  {
    name: 'Team',
    price: '$299',
    period: '/month',
    description: 'For growing teams with advanced needs',
    features: ['500 Tickets/mo', '10 Repositories', '10 Seats', 'SSO Support', 'Audit Logs'],
    cta: 'Start Free Trial',
    href: '/register?plan=team',
  },
];

const faqs = [
  {
    question: 'How long does JiraFlow take to set up?',
    answer:
      'Most teams connect Jira and run their first triage automation in under 10 minutes. No custom code required.',
  },
  {
    question: 'Will JiraFlow change our existing Jira workflows?',
    answer:
      'No. JiraFlow layers on top of your current Jira projects and rules. You control exactly what it can automate.',
  },
  {
    question: 'Can we review AI actions before they apply?',
    answer:
      'Yes. You can run in suggestion-only mode first, then enable auto-apply once your team is comfortable.',
  },
  {
    question: 'Is enterprise security included?',
    answer:
      'Yes. JiraFlow supports encryption in transit and at rest, auditability, and enterprise-ready access controls.',
  },
];

const faqSchemaJsonLd = {
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: faqs.map((faq) => ({
    '@type': 'Question',
    name: faq.question,
    acceptedAnswer: {
      '@type': 'Answer',
      text: faq.answer,
    },
  })),
};

import { BookDemoModal } from '@/components/book-demo-modal';

export default function HomePage() {
  return (
    <>
      <Script
        id="faq-schema"
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqSchemaJsonLd) }}
      />
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-primary/5 via-background to-background">
        <div className="container relative z-10 py-24 md:py-32">
          <div className="mx-auto max-w-3xl text-center">
            <Badge variant="secondary" className="mb-4">
              <Star className="mr-1 h-3 w-3 fill-yellow-500 text-yellow-500" />
              Now with GPT-5 Integration
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl md:text-6xl">
              Stop Managing Tickets.
              <span className="gradient-text block">Start Shipping Features.</span>
            </h1>
            <p className="mt-6 text-lg text-muted-foreground md:text-xl">
              JiraFlow uses AI to automatically triage, prioritize, and assign your Jira
              tickets. Save hours every week and let your team focus on what matters.
            </p>
            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="xl" asChild>
                <Link href="/register">
                  Start Free Trial
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
              <BookDemoModal />
            </div>
            <p className="mt-4 text-sm text-muted-foreground flex items-center justify-center gap-2">
              <Shield className="h-4 w-4 text-green-500" /> No credit card required. 14-day free trial. SOC 2 Compliant.
            </p>
          </div>
        </div>

        {/* Background decoration */}
        <div className="absolute inset-0 -z-10 h-full w-full bg-[linear-gradient(to_right,#8080800a_1px,transparent_1px),linear-gradient(to_bottom,#8080800a_1px,transparent_1px)] bg-[size:14px_24px]" />
        <div className="absolute left-0 right-0 top-0 -z-10 m-auto h-[310px] w-[310px] rounded-full bg-primary/20 blur-[100px]" />
      </section>

      {/* Logo Cloud */}
      <section className="border-y bg-muted/30 py-12">
        <div className="container">
          <p className="text-center text-sm text-muted-foreground mb-8">
            Trusted by engineering teams at
          </p>
          <div className="flex flex-wrap justify-center items-center gap-8 md:gap-12">
            {logos.map((logo) => (
              <div
                key={logo}
                className="text-xl font-semibold text-muted-foreground/50"
              >
                {logo}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <Badge variant="outline" className="mb-4">
              Features
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Everything you need to automate Jira
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Powerful features that save time and reduce manual work for your entire
              team.
            </p>
          </div>

          <div className="mt-16 grid gap-8 md:grid-cols-2 lg:grid-cols-3">
            {features.map((feature) => (
              <div
                key={feature.title}
                className="group relative rounded-lg border p-6 hover:border-primary/50 transition-colors"
              >
                <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-primary">
                  <feature.icon className="h-6 w-6" />
                </div>
                <h3 className="mt-4 font-semibold">{feature.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Stats Section */}
      <section className="border-y bg-muted/30 py-16">
        <div className="container">
          <div className="grid grid-cols-2 gap-8 md:grid-cols-4">
            {stats.map((stat) => (
              <div key={stat.label} className="text-center">
                <div className="text-3xl font-bold md:text-4xl">{stat.value}</div>
                <div className="mt-1 text-sm text-muted-foreground">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="py-24 md:py-32" id="pricing">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <Badge variant="outline" className="mb-4">
              Pricing
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Simple, transparent pricing
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Choose the plan that fits your team size. All plans include a 14-day free trial.
            </p>
          </div>
          <div className="mt-16 grid gap-8 md:grid-cols-3">
            {plans.map((plan) => (
              <div
                key={plan.name}
                className={`relative flex flex-col rounded-xl border bg-card p-6 shadow-sm ${
                  plan.popular ? 'border-primary shadow-md scale-105' : ''
                }`}
              >
                {plan.popular && (
                  <div className="absolute -top-4 left-0 right-0 mx-auto w-fit rounded-full bg-primary px-3 py-1 text-xs font-medium text-primary-foreground">
                    Most Popular
                  </div>
                )}
                <div className="mb-4">
                  <h3 className="text-lg font-semibold">{plan.name}</h3>
                  <p className="text-sm text-muted-foreground">{plan.description}</p>
                </div>
                <div className="mb-6">
                  <span className="text-4xl font-bold">{plan.price}</span>
                  <span className="text-muted-foreground">{plan.period}</span>
                </div>
                <ul className="mb-6 flex-1 space-y-3">
                  {plan.features.map((feature) => (
                    <li key={feature} className="flex items-center gap-2 text-sm">
                      <CheckCircle2 className="h-4 w-4 text-primary" />
                      {feature}
                    </li>
                  ))}
                </ul>
                <Button asChild className="w-full" variant={plan.popular ? 'default' : 'outline'}>
                  <Link href={plan.href}>{plan.cta}</Link>
                </Button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Testimonials Section */}
      <section className="py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <Badge variant="outline" className="mb-4">
              Testimonials
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Loved by engineering teams
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              See what teams are saying about JiraFlow
            </p>
          </div>

          <div className="mt-16 grid gap-8 md:grid-cols-3">
            {testimonials.map((testimonial) => (
              <div
                key={testimonial.author}
                className="rounded-lg border bg-card p-6"
              >
                <div className="flex gap-1 mb-4">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <Star
                      key={i}
                      className="h-4 w-4 fill-yellow-500 text-yellow-500"
                    />
                  ))}
                </div>
                <p className="text-sm text-muted-foreground">
                  &ldquo;{testimonial.quote}&rdquo;
                </p>
                <div className="mt-4 flex items-center gap-3">
                  <div className="h-10 w-10 rounded-full bg-muted flex items-center justify-center">
                    <span className="text-sm font-medium">
                      {testimonial.author.charAt(0)}
                    </span>
                  </div>
                  <div>
                    <div className="text-sm font-medium">{testimonial.author}</div>
                    <div className="text-xs text-muted-foreground">
                      {testimonial.role} at {testimonial.company}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="border-t py-20 md:py-24">
        <div className="container max-w-3xl">
          <div className="text-center">
            <Badge variant="outline" className="mb-4">
              FAQ
            </Badge>
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Common questions before you start
            </h2>
          </div>
          <Accordion type="single" collapsible className="mt-10 w-full">
            {faqs.map((faq) => (
              <AccordionItem key={faq.question} value={faq.question}>
                <AccordionTrigger className="text-left">{faq.question}</AccordionTrigger>
                <AccordionContent className="text-muted-foreground">
                  {faq.answer}
                </AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </section>

      <ChatAccessWall />

      {/* CTA Section */}
      <section className="border-t bg-muted/30 py-24 md:py-32 pb-28 md:pb-32">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Ready to automate your Jira workflow?
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Join thousands of teams already saving hours every week with JiraFlow.
            </p>
            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="xl" asChild>
                <Link href="/register">
                  Get Started Free
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
              <BookDemoModal />
            </div>
            <div className="mt-8 flex flex-wrap justify-center gap-6 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-green-500" />
                14-day free trial
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-green-500" />
                No credit card required
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-green-500" />
                Cancel anytime
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Mobile sticky CTA */}
      <MobileStickyCta />
    </>
  );
}
