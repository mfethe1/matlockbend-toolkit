import pool, { adminDb } from '@/lib/db'
import { redactEmail, redactFileName } from '@/lib/upload-audit'

export type UsageActorSnapshot = {
  userId?: string | null
  userEmail?: string | null
  subscriptionTier?: string | null
  subscriptionStatus?: string | null
  paymentStatus?: string | null
  credits?: number | null
  monthlyCreditLimit?: number | null
  creditsUsedThisPeriod?: number | null
}

export type UsageAuditRecord = {
  route: string
  eventName: string
  statusCode: number
  success: boolean
  blocked?: boolean
  estimateId?: string | null
  actor?: UsageActorSnapshot | null
  rawInput?: unknown
  uploadRefs?: unknown
  generatedOutput?: unknown
  metadata?: unknown
}

export type UsageAuditSummary = {
  windowHours: number
  totals: {
    events: number
    successes: number
    blocked: number
    signedIn: number
    anonymous: number
  }
  byRoute: Array<{
    route: string
    events: number
    successes: number
    blocked: number
  }>
  recent: Array<{
    id: string
    route: string
    event_name: string
    status_code: number
    success: boolean
    blocked: boolean
    estimate_id: string | null
    user_email: string | null
    subscription_tier: string | null
    subscription_status: string | null
    payment_status: string | null
    raw_input: unknown
    upload_refs: unknown
    generated_output: unknown
    created_at: string
  }>
}

let initPromise: Promise<void> | null = null

function toJson(value: unknown): string {
  return JSON.stringify(value ?? {})
}

function derivePaymentStatus(profile: Record<string, any> | null): string | null {
  if (!profile) return null

  const subscriptionStatus = profile.subscription_status ?? null
  const subscriptionTier = profile.subscription_tier ?? null
  const stripeCustomerId = profile.stripe_customer_id ?? null
  const credits = Number(profile.credits ?? 0)

  if (subscriptionStatus === 'active' && subscriptionTier && subscriptionTier !== 'free') {
    return 'paid'
  }

  if (subscriptionStatus === 'past_due') {
    return 'past_due'
  }

  if (subscriptionStatus === 'canceled') {
    return 'canceled'
  }

  if (stripeCustomerId) {
    return 'billing_profile_present'
  }

  if (credits > 0) {
    return 'free_with_credits'
  }

  return 'unpaid'
}

async function ensureUsageEventsTable() {
  if (!initPromise) {
    initPromise = (async () => {
      await pool.query(`
        CREATE TABLE IF NOT EXISTS usage_events (
          id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
          route TEXT NOT NULL,
          event_name TEXT NOT NULL,
          status_code INTEGER NOT NULL,
          success BOOLEAN NOT NULL DEFAULT false,
          blocked BOOLEAN NOT NULL DEFAULT false,
          estimate_id UUID NULL,
          user_id UUID NULL,
          user_email TEXT NULL,
          subscription_tier TEXT NULL,
          subscription_status TEXT NULL,
          payment_status TEXT NULL,
          credits INTEGER NULL,
          monthly_credit_limit INTEGER NULL,
          credits_used_this_period INTEGER NULL,
          raw_input JSONB NOT NULL DEFAULT '{}'::jsonb,
          upload_refs JSONB NOT NULL DEFAULT '[]'::jsonb,
          generated_output JSONB NOT NULL DEFAULT '{}'::jsonb,
          metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
          created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        CREATE INDEX IF NOT EXISTS idx_usage_events_created_at ON usage_events(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_usage_events_route_created_at ON usage_events(route, created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_usage_events_user_id ON usage_events(user_id);
      `)
    })()
  }

  await initPromise
}

export async function getUsageActorSnapshot(userId: string, userEmail?: string | null): Promise<UsageActorSnapshot> {
  if (!adminDb) {
    return {
      userId,
      userEmail: userEmail ?? null,
    }
  }

  try {
    const { data: profile } = await adminDb
      .from('profiles')
      .select('credits, monthly_credit_limit, credits_used_this_period, subscription_tier, subscription_status, stripe_customer_id')
      .eq('id', userId)
      .single()

    return {
      userId,
      userEmail: userEmail ?? null,
      subscriptionTier: profile?.subscription_tier ?? null,
      subscriptionStatus: profile?.subscription_status ?? null,
      paymentStatus: derivePaymentStatus(profile ?? null),
      credits: profile?.credits ?? null,
      monthlyCreditLimit: profile?.monthly_credit_limit ?? null,
      creditsUsedThisPeriod: profile?.credits_used_this_period ?? null,
    }
  } catch (error) {
    console.warn('[UsageAudit] Failed to load actor snapshot:', error)
    return {
      userId,
      userEmail: userEmail ?? null,
    }
  }
}

export async function logUsageEvent(record: UsageAuditRecord): Promise<void> {
  try {
    await ensureUsageEventsTable()
    await pool.query(
      `
      INSERT INTO usage_events (
        route,
        event_name,
        status_code,
        success,
        blocked,
        estimate_id,
        user_id,
        user_email,
        subscription_tier,
        subscription_status,
        payment_status,
        credits,
        monthly_credit_limit,
        credits_used_this_period,
        raw_input,
        upload_refs,
        generated_output,
        metadata
      ) VALUES (
        $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15::jsonb,$16::jsonb,$17::jsonb,$18::jsonb
      )
      `,
      [
        record.route,
        record.eventName,
        record.statusCode,
        record.success,
        record.blocked ?? false,
        record.estimateId ?? null,
        record.actor?.userId ?? null,
        record.actor?.userEmail ?? null,
        record.actor?.subscriptionTier ?? null,
        record.actor?.subscriptionStatus ?? null,
        record.actor?.paymentStatus ?? null,
        record.actor?.credits ?? null,
        record.actor?.monthlyCreditLimit ?? null,
        record.actor?.creditsUsedThisPeriod ?? null,
        toJson(record.rawInput),
        toJson(record.uploadRefs ?? []),
        toJson(record.generatedOutput),
        toJson(record.metadata),
      ],
    )
  } catch (error) {
    console.warn('[UsageAudit] Log skipped:', error)
  }
}

export async function getUsageSummary(hours = 168, limit = 50): Promise<UsageAuditSummary> {
  await ensureUsageEventsTable()

  const totalResult = await pool.query(
    `
    SELECT
      COUNT(*)::int AS events,
      COUNT(*) FILTER (WHERE success)::int AS successes,
      COUNT(*) FILTER (WHERE blocked)::int AS blocked,
      COUNT(*) FILTER (WHERE user_id IS NOT NULL)::int AS signed_in,
      COUNT(*) FILTER (WHERE user_id IS NULL)::int AS anonymous
    FROM usage_events
    WHERE created_at >= now() - ($1 || ' hours')::interval
    `,
    [String(hours)],
  )

  const byRouteResult = await pool.query(
    `
    SELECT
      route,
      COUNT(*)::int AS events,
      COUNT(*) FILTER (WHERE success)::int AS successes,
      COUNT(*) FILTER (WHERE blocked)::int AS blocked
    FROM usage_events
    WHERE created_at >= now() - ($1 || ' hours')::interval
    GROUP BY route
    ORDER BY events DESC, route ASC
    `,
    [String(hours)],
  )

  const recentResult = await pool.query(
    `
    SELECT
      id,
      route,
      event_name,
      status_code,
      success,
      blocked,
      estimate_id,
      user_email,
      subscription_tier,
      subscription_status,
      payment_status,
      raw_input,
      upload_refs,
      generated_output,
      created_at
    FROM usage_events
    ORDER BY created_at DESC
    LIMIT $1
    `,
    [limit],
  )

  return {
    windowHours: hours,
    totals: {
      events: totalResult.rows[0]?.events ?? 0,
      successes: totalResult.rows[0]?.successes ?? 0,
      blocked: totalResult.rows[0]?.blocked ?? 0,
      signedIn: totalResult.rows[0]?.signed_in ?? 0,
      anonymous: totalResult.rows[0]?.anonymous ?? 0,
    },
    byRoute: (byRouteResult.rows ?? []).map((row) => ({
      route: row.route,
      events: row.events,
      successes: row.successes,
      blocked: row.blocked,
    })),
    recent: (recentResult.rows ?? []).map((row) => ({
      id: row.id,
      route: row.route,
      event_name: row.event_name,
      status_code: row.status_code,
      success: row.success,
      blocked: row.blocked,
      estimate_id: row.estimate_id,
      user_email: redactEmail(row.user_email),
      subscription_tier: row.subscription_tier,
      subscription_status: row.subscription_status,
      payment_status: row.payment_status,
      raw_input: row.raw_input,
      upload_refs: Array.isArray(row.upload_refs)
        ? row.upload_refs.map((upload: Record<string, any>) => ({
            ...upload,
            fileName: redactFileName(upload.fileName ?? upload.file_name),
          }))
        : row.upload_refs,
      generated_output: row.generated_output,
      created_at: row.created_at,
    })),
  }
}
