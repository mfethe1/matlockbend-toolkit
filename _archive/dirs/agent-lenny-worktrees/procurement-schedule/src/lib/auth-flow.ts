export type AuthCallbackDecisionInput = {
  hasCode: boolean
  isConfigured: boolean
  exchangeError: boolean
}

export function getAuthCallbackRedirect(input: AuthCallbackDecisionInput): string {
  if (!input.hasCode) return '/login?error=auth_callback'
  if (!input.isConfigured) return '/dashboard'
  if (input.exchangeError) return '/login?error=auth_callback'
  return '/dashboard'
}
