'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  CheckCircle2,
  Circle,
  Zap,
  Ticket,
  Users,
  GitBranch,
  Settings,
  ArrowRight,
  X,
  Sparkles,
} from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { cn } from '@/lib/utils';
import { useOnboarding } from './use-onboarding';

interface OnboardingStep {
  id: string;
  title: string;
  description: string;
  icon: React.ElementType;
  action?: {
    label: string;
    href?: string;
    onClick?: () => void;
  };
  estimatedMinutes: number;
}

const ONBOARDING_STEPS: OnboardingStep[] = [
  {
    id: 'explore-dashboard',
    title: 'Explore your dashboard',
    description: 'Get familiar with the overview — ticket counts, AI insights, and team activity.',
    icon: Sparkles,
    estimatedMinutes: 1,
  },
  {
    id: 'create-first-ticket',
    title: 'Create your first ticket',
    description: 'Log a real or test issue to see how AI triage categorises and prioritises it instantly.',
    icon: Ticket,
    action: { label: 'Go to Tickets', href: '/dashboard/tickets' },
    estimatedMinutes: 1,
  },
  {
    id: 'connect-integration',
    title: 'Connect a repository or Jira',
    description: 'Sync your existing issues in one click — GitHub, GitLab, or Jira supported.',
    icon: GitBranch,
    action: { label: 'Set up integrations', href: '/dashboard/integrations' },
    estimatedMinutes: 2,
  },
  {
    id: 'invite-teammate',
    title: 'Invite a teammate',
    description: 'Add a colleague so you can assign tickets and collaborate right away.',
    icon: Users,
    action: { label: 'Manage team', href: '/dashboard/settings' },
    estimatedMinutes: 1,
  },
  {
    id: 'configure-ai',
    title: 'Configure AI triage rules',
    description: 'Tell the AI how to label, prioritise, and route tickets for your team.',
    icon: Settings,
    action: { label: 'Open settings', href: '/dashboard/settings' },
    estimatedMinutes: 2,
  },
];

interface OnboardingModalProps {
  /** Called when the modal is closed (dismiss or finish) */
  onClose?: () => void;
}

export function OnboardingModal({ onClose }: OnboardingModalProps) {
  const router = useRouter();
  const { state, isOpen, completeStep, markCompleted, dismiss } = useOnboarding();
  const [activeStep, setActiveStep] = useState(0);

  if (!state) return null; // SSR guard

  const completedSteps = state.completedSteps;
  const progress = Math.round((completedSteps.length / ONBOARDING_STEPS.length) * 100);
  const allDone = completedSteps.length === ONBOARDING_STEPS.length;

  const handleAction = (step: OnboardingStep) => {
    completeStep(step.id);
    if (step.action?.href) {
      dismiss();
      onClose?.();
      router.push(step.action.href);
    } else if (step.action?.onClick) {
      step.action.onClick();
    }
    // Advance to next incomplete step
    const nextIdx = ONBOARDING_STEPS.findIndex(
      (s, i) => i > activeStep && !completedSteps.includes(s.id)
    );
    if (nextIdx !== -1) setActiveStep(nextIdx);
  };

  const handleClose = () => {
    if (allDone) {
      markCompleted();
    } else {
      dismiss();
    }
    onClose?.();
  };

  const totalMinutes = ONBOARDING_STEPS.reduce((acc, s) => acc + s.estimatedMinutes, 0);

  return (
    <Dialog open={isOpen} onOpenChange={(open) => { if (!open) handleClose(); }}>
      <DialogContent className="max-w-lg" aria-describedby="onboarding-desc">
        <DialogHeader>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Zap className="h-5 w-5 text-primary" />
              <DialogTitle>Get started in ~{totalMinutes} minutes</DialogTitle>
            </div>
          </div>
          <DialogDescription id="onboarding-desc">
            Follow these steps to get the most out of IssueFlow. You can always come back to this guide.
          </DialogDescription>
        </DialogHeader>

        {/* Progress bar */}
        <div className="space-y-1">
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>{completedSteps.length} of {ONBOARDING_STEPS.length} complete</span>
            <span>{progress}%</span>
          </div>
          <Progress value={progress} className="h-2" aria-label={`Onboarding progress: ${progress}%`} />
        </div>

        {/* Steps list */}
        <div className="space-y-2 max-h-[340px] overflow-y-auto pr-1" role="list" aria-label="Onboarding checklist">
          {ONBOARDING_STEPS.map((step, idx) => {
            const done = completedSteps.includes(step.id);
            const isActive = idx === activeStep;
            const Icon = step.icon;

            return (
              <button
                key={step.id}
                role="listitem"
                onClick={() => setActiveStep(idx)}
                className={cn(
                  'w-full text-left rounded-lg border p-3 transition-colors',
                  isActive ? 'border-primary/50 bg-primary/5' : 'border-transparent hover:border-muted',
                  done && 'opacity-60'
                )}
                aria-pressed={isActive}
                aria-label={`${done ? 'Completed: ' : ''}${step.title}`}
              >
                <div className="flex items-start gap-3">
                  <div className="mt-0.5 flex-shrink-0">
                    {done ? (
                      <CheckCircle2 className="h-5 w-5 text-green-500" aria-hidden="true" />
                    ) : (
                      <Circle className="h-5 w-5 text-muted-foreground" aria-hidden="true" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <Icon className="h-4 w-4 text-primary flex-shrink-0" aria-hidden="true" />
                      <p className="font-medium text-sm">{step.title}</p>
                      <span className="text-xs text-muted-foreground ml-auto flex-shrink-0">
                        ~{step.estimatedMinutes}m
                      </span>
                    </div>
                    {isActive && (
                      <div className="mt-2 space-y-2">
                        <p className="text-sm text-muted-foreground">{step.description}</p>
                        <div className="flex gap-2">
                          {!done && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={(e) => {
                                e.stopPropagation();
                                completeStep(step.id);
                              }}
                            >
                              <CheckCircle2 className="h-3.5 w-3.5 mr-1" />
                              Mark done
                            </Button>
                          )}
                          {step.action && !done && (
                            <Button
                              size="sm"
                              onClick={(e) => {
                                e.stopPropagation();
                                handleAction(step);
                              }}
                            >
                              {step.action.label}
                              <ArrowRight className="h-3.5 w-3.5 ml-1" />
                            </Button>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between pt-2 border-t">
          <Button variant="ghost" size="sm" onClick={handleClose}>
            {allDone ? 'Finish' : 'Remind me later'}
          </Button>
          {allDone && (
            <Button size="sm" onClick={() => { markCompleted(); onClose?.(); }}>
              <CheckCircle2 className="h-4 w-4 mr-1" />
              All done!
            </Button>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}
