'use client';

/**
 * @fileoverview PlanCard Component
 *
 * Displays a pricing plan card with features, pricing, and CTA button.
 * Optimized with React.memo to prevent unnecessary re-renders.
 *
 * @module components/pricing/plan-card
 *
 * @example
 * <PlanCard
 *   name="Team"
 *   description="For scaling organizations"
 *   price={299}
 *   interval="month"
 *   features={[
 *     { text: '10,000 tickets/month', included: true },
 *     { text: 'Priority support', included: true },
 *   ]}
 *   isPopular
 *   onSelect={() => handleUpgrade()}
 * />
 */

'use client';

import { memo, useMemo } from 'react';
import Link from 'next/link';
import { Check } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

/**
 * Represents a feature in a pricing plan
 */
export interface PlanFeature {
  text: string;
  included: boolean;
}

export interface PlanCardProps {
  name: string;
  description: string;
  price: number | 'Custom';
  interval: 'month' | 'year';
  features: PlanFeature[];
  isPopular?: boolean;
  ctaText?: string;
  ctaLink?: string;
  isCurrentPlan?: boolean;
  onSelect?: () => void;
}

export const PlanCard = memo(function PlanCard({
  name,
  description,
  price,
  interval,
  features,
  isPopular,
  ctaText = 'Get Started',
  ctaLink = '/register',
  isCurrentPlan,
  onSelect,
}: PlanCardProps) {
  const priceDisplay = useMemo(
    () => (price === 'Custom' ? 'Custom' : `$${price}`),
    [price]
  );
  const intervalDisplay = useMemo(
    () => (price !== 'Custom' ? `/${interval === 'month' ? 'mo' : 'yr'}` : ''),
    [price, interval]
  );

  return (
    <Card
      className={cn(
        'relative flex flex-col',
        isPopular && 'border-primary shadow-lg scale-105'
      )}
    >
      {isPopular && (
        <div className="absolute -top-3 left-0 right-0 flex justify-center">
          <Badge className="bg-primary">Most Popular</Badge>
        </div>
      )}

      <CardHeader className={cn(isPopular && 'pt-8')}>
        <CardTitle className="text-xl">{name}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>

      <CardContent className="flex-1">
        <div className="mb-6">
          <span className="text-4xl font-bold">{priceDisplay}</span>
          <span className="text-muted-foreground">{intervalDisplay}</span>
        </div>

        <ul className="space-y-3">
          {features.map((feature, index) => (
            <li key={index} className="flex items-start gap-3">
              <Check
                className={cn(
                  'h-5 w-5 flex-shrink-0 mt-0.5',
                  feature.included ? 'text-green-500' : 'text-muted-foreground/30'
                )}
              />
              <span
                className={cn(
                  'text-sm',
                  !feature.included && 'text-muted-foreground line-through'
                )}
              >
                {feature.text}
              </span>
            </li>
          ))}
        </ul>
      </CardContent>

      <CardFooter>
        {isCurrentPlan ? (
          <Button className="w-full" variant="outline" disabled>
            Current Plan
          </Button>
        ) : onSelect ? (
          <Button
            className="w-full"
            variant={isPopular ? 'default' : 'outline'}
            onClick={onSelect}
          >
            {ctaText}
          </Button>
        ) : (
          <Button
            className="w-full"
            variant={isPopular ? 'default' : 'outline'}
            asChild
          >
            <Link href={ctaLink}>{ctaText}</Link>
          </Button>
        )}
      </CardFooter>
    </Card>
  );
});
