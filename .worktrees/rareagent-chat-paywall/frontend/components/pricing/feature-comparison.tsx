'use client';

import { memo } from 'react';
import { Check, X } from 'lucide-react';
import { cn } from '@/lib/utils';

interface FeatureRow {
  name: string;
  free: boolean | string;
  starter: boolean | string;
  team: boolean | string;
  enterprise: boolean | string;
}

const features: FeatureRow[] = [
  { name: 'Tickets per month', free: '100', starter: '1,000', team: '10,000', enterprise: 'Unlimited' },
  { name: 'Team members', free: '1', starter: '5', team: '25', enterprise: 'Unlimited' },
  { name: 'Repositories', free: '1', starter: '5', team: '25', enterprise: 'Unlimited' },
  { name: 'AI-powered triage', free: true, starter: true, team: true, enterprise: true },
  { name: 'Auto-assignment', free: false, starter: true, team: true, enterprise: true },
  { name: 'Custom workflows', free: false, starter: '5', team: 'Unlimited', enterprise: 'Unlimited' },
  { name: 'Analytics dashboard', free: 'Basic', starter: 'Standard', team: 'Advanced', enterprise: 'Custom' },
  { name: 'API access', free: false, starter: true, team: true, enterprise: true },
  { name: 'Integrations', free: '2', starter: '10', team: 'All', enterprise: 'All + Custom' },
  { name: 'SSO / SAML', free: false, starter: false, team: true, enterprise: true },
  { name: 'Audit logs', free: false, starter: false, team: true, enterprise: true },
  { name: 'Priority support', free: false, starter: 'Email', team: 'Chat', enterprise: '24/7 Phone' },
  { name: 'Custom AI training', free: false, starter: false, team: false, enterprise: true },
  { name: 'Dedicated account manager', free: false, starter: false, team: false, enterprise: true },
  { name: 'SLA guarantee', free: false, starter: '99.5%', team: '99.9%', enterprise: '99.99%' },
];

const FeatureValue = memo(function FeatureValue({ value }: { value: boolean | string }) {
  if (value === true) {
    return <Check className="h-5 w-5 text-green-500 mx-auto" />;
  }
  if (value === false) {
    return <X className="h-5 w-5 text-muted-foreground/30 mx-auto" />;
  }
  return <span className="text-sm">{value}</span>;
});

// Static array - defined outside component to prevent recreation on each render
const plans = ['Free', 'Starter', 'Team', 'Enterprise'] as const;

export const FeatureComparison = memo(function FeatureComparison() {

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b">
            <th className="text-left py-4 px-4 font-semibold">Features</th>
            {plans.map((plan) => (
              <th key={plan} className="text-center py-4 px-4 font-semibold min-w-[120px]">
                {plan}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {features.map((feature, index) => (
            <tr
              key={feature.name}
              className={cn(
                'border-b',
                index % 2 === 0 && 'bg-muted/30'
              )}
            >
              <td className="py-3 px-4 text-sm">{feature.name}</td>
              <td className="py-3 px-4 text-center">
                <FeatureValue value={feature.free} />
              </td>
              <td className="py-3 px-4 text-center">
                <FeatureValue value={feature.starter} />
              </td>
              <td className="py-3 px-4 text-center">
                <FeatureValue value={feature.team} />
              </td>
              <td className="py-3 px-4 text-center">
                <FeatureValue value={feature.enterprise} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
});
