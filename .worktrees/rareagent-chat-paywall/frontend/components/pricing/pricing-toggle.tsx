'use client';

import { memo } from 'react';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface PricingToggleProps {
  isYearly: boolean;
  onToggle: (yearly: boolean) => void;
  savings?: number;
}

export const PricingToggle = memo(function PricingToggle({ isYearly, onToggle, savings = 20 }: PricingToggleProps) {
  return (
    <div className="flex items-center justify-center gap-4">
      <span
        className={cn(
          'text-sm font-medium transition-colors',
          !isYearly ? 'text-foreground' : 'text-muted-foreground'
        )}
      >
        Monthly
      </span>
      <Switch
        checked={isYearly}
        onCheckedChange={onToggle}
        aria-label="Toggle annual billing"
      />
      <span
        className={cn(
          'text-sm font-medium transition-colors',
          isYearly ? 'text-foreground' : 'text-muted-foreground'
        )}
      >
        Yearly
      </span>
      {isYearly && (
        <Badge variant="success" className="ml-2">
          Save {savings}%
        </Badge>
      )}
    </div>
  );
});
