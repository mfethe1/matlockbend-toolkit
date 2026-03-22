export const rareAgentConfig = {
  chatEnabled: process.env.NEXT_PUBLIC_RAREAGENT_CHAT_ENABLED !== 'false',
  requireAuth: process.env.NEXT_PUBLIC_RAREAGENT_CHAT_REQUIRE_AUTH !== 'false',
  requireSubscription: process.env.NEXT_PUBLIC_RAREAGENT_CHAT_REQUIRE_SUBSCRIPTION !== 'false',
  leadCaptureEnabled: process.env.NEXT_PUBLIC_RAREAGENT_LEAD_CAPTURE_ENABLED !== 'false',
  publicBriefEnabled: process.env.NEXT_PUBLIC_RAREAGENT_BRIEF_PUBLIC !== 'false',
} as const;

export type RareAgentConfig = typeof rareAgentConfig;
