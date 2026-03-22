'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { PlanCard, type PlanFeature } from '@/components/pricing/plan-card';
import { PricingToggle } from '@/components/pricing/pricing-toggle';
import { FeatureComparison } from '@/components/pricing/feature-comparison';
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion';
import { ArrowRight, MessageCircle } from 'lucide-react';
import { PLAN_LIST, ANNUAL_SAVINGS_PERCENT } from '@/lib/constants/plans';

const faqs = [
  {
    question: 'Can I change plans at any time?',
    answer:
      'Yes! You can upgrade or downgrade your plan at any time. When upgrading, you\'ll be prorated for the remaining time. When downgrading, the change takes effect at your next billing cycle.',
  },
  {
    question: 'What happens when I exceed my ticket limit?',
    answer:
      'We\'ll notify you when you reach 80% of your limit. If you exceed your limit, your workflows will continue to run, but you\'ll be prompted to upgrade. We never stop your automations abruptly.',
  },
  {
    question: 'Do you offer discounts for startups or nonprofits?',
    answer:
      'Yes! We offer 50% off for verified startups (less than 2 years old, under $5M in funding) and nonprofits. Contact us at startup@jiraflow.dev or nonprofit@jiraflow.dev.',
  },
  {
    question: 'What payment methods do you accept?',
    answer:
      'We accept all major credit cards (Visa, Mastercard, American Express). Enterprise customers can also pay via invoice with NET 30 terms.',
  },
  {
    question: 'Is there a free trial?',
    answer:
      'Yes! All paid plans come with a 14-day free trial. No credit card required to start. You\'ll have full access to all features during the trial period.',
  },
  {
    question: 'Can I get a demo before purchasing?',
    answer:
      'Absolutely! We offer personalized demos for teams of all sizes. Book a demo at jiraflow.dev/demo and we\'ll walk you through the platform based on your specific use case.',
  },
  {
    question: 'What\'s your refund policy?',
    answer:
      'We offer a 30-day money-back guarantee on all paid plans. If you\'re not satisfied for any reason, contact us within 30 days for a full refund.',
  },
  {
    question: 'Do you offer annual billing?',
    answer:
      'Yes! Annual billing saves you 20% compared to monthly billing. All annual plans are billed upfront for the full year.',
  },
];

export default function PricingPage() {
  const [isYearly, setIsYearly] = useState(false);

  return (
    <>
      {/* Hero Section */}
      <section className="py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-3xl text-center">
            <Badge variant="outline" className="mb-4">
              Pricing
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
              Simple, transparent pricing
            </h1>
            <p className="mt-4 text-lg text-muted-foreground">
              Start free, scale as you grow. All plans include a 14-day trial.
            </p>

            <div className="mt-8">
              <PricingToggle
                isYearly={isYearly}
                onToggle={setIsYearly}
                savings={ANNUAL_SAVINGS_PERCENT}
              />
            </div>
          </div>

          {/* Pricing Cards */}
          <div className="mt-16 grid gap-8 md:grid-cols-2 lg:grid-cols-4">
            {PLAN_LIST.map((plan) => {
              const price = isYearly
                ? plan.yearlyPrice === 'Custom'
                  ? 'Custom'
                  : Math.round(plan.yearlyPrice / 12)
                : plan.monthlyPrice;

              return (
                <PlanCard
                  key={plan.name}
                  name={plan.name}
                  description={plan.description}
                  price={price}
                  interval={isYearly ? 'year' : 'month'}
                  features={plan.features}
                  isPopular={plan.isPopular}
                  ctaText={plan.ctaText}
                  ctaLink={plan.ctaLink}
                />
              );
            })}
          </div>
        </div>
      </section>

      {/* Feature Comparison */}
      <section className="border-t py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center mb-16">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Compare all features
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              A detailed look at what&apos;s included in each plan
            </p>
          </div>

          <FeatureComparison />
        </div>
      </section>

      {/* FAQ Section */}
      <section className="border-t bg-muted/30 py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-3xl">
            <div className="text-center mb-16">
              <Badge variant="outline" className="mb-4">
                FAQ
              </Badge>
              <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
                Frequently asked questions
              </h2>
              <p className="mt-4 text-lg text-muted-foreground">
                Everything you need to know about our pricing
              </p>
            </div>

            <Accordion type="single" collapsible className="w-full">
              {faqs.map((faq, index) => (
                <AccordionItem key={index} value={`item-${index}`}>
                  <AccordionTrigger className="text-left">
                    {faq.question}
                  </AccordionTrigger>
                  <AccordionContent className="text-muted-foreground">
                    {faq.answer}
                  </AccordionContent>
                </AccordionItem>
              ))}
            </Accordion>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="border-t py-24 md:py-32">
        <div className="container">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Still have questions?
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Our team is here to help you find the right plan for your needs.
            </p>
            <div className="mt-10 flex flex-col sm:flex-row gap-4 justify-center">
              <Button size="lg" asChild>
                <Link href="/register">
                  Start Free Trial
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Link>
              </Button>
              <Button size="lg" variant="outline" asChild>
                <Link href="/contact">
                  <MessageCircle className="mr-2 h-4 w-4" />
                  Talk to Sales
                </Link>
              </Button>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
