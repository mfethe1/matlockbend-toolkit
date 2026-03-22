import { describe, expect, it } from 'vitest'
import { getAuthCallbackRedirect } from '../src/lib/auth-flow'

describe('auth callback matrix', () => {
  it('redirects to login error without code', () => {
    expect(getAuthCallbackRedirect({ hasCode: false, isConfigured: true, exchangeError: false })).toBe('/login?error=auth_callback')
  })

  it('redirects to dashboard if supabase is not configured', () => {
    expect(getAuthCallbackRedirect({ hasCode: true, isConfigured: false, exchangeError: false })).toBe('/dashboard')
  })

  it('redirects to login error on exchange failure', () => {
    expect(getAuthCallbackRedirect({ hasCode: true, isConfigured: true, exchangeError: true })).toBe('/login?error=auth_callback')
  })

  it('redirects to dashboard on exchange success', () => {
    expect(getAuthCallbackRedirect({ hasCode: true, isConfigured: true, exchangeError: false })).toBe('/dashboard')
  })
})
