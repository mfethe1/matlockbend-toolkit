/**
 * Database helpers — Supabase admin client + Postgres pool fallback
 */

import { createClient } from '@supabase/supabase-js'
import { Pool } from 'pg'

// ─── Supabase admin client (for server-side operations) ───
const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL || ''
const supabaseServiceKey = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || ''

export const adminDb = (supabaseUrl && supabaseServiceKey && supabaseUrl.startsWith('http'))
  ? createClient(supabaseUrl, supabaseServiceKey, {
      auth: { autoRefreshToken: false, persistSession: false },
    })
  : null as unknown as ReturnType<typeof createClient>

// ─── Raw Postgres pool (for audit logs, etc.) ───
// Lazy initialization to avoid blocking startup if DB is unreachable
let _pool: Pool | null = null;

function getPool(): Pool {
  if (!_pool) {
    _pool = new Pool({
      connectionString: process.env.DATABASE_URL || 'postgresql://localhost:5432/bidcraft',
      max: 5,
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 5000,
    });
    _pool.on('error', (err) => {
      console.error('[db] Pool error:', err.message);
    });
  }
  return _pool;
}

export default new Proxy({} as Pool, {
  get(_target, prop) {
    const pool = getPool();
    const val = (pool as unknown as Record<string | symbol, unknown>)[prop];
    return typeof val === 'function' ? val.bind(pool) : val;
  }
});

/**
 * Save or update an estimate in the database.
 * Supports both positional args (id, data, userId) and object-style args.
 */
export async function saveEstimate(
  idOrOpts: string | { id: string; userId?: string | null; projectName?: string; data: Record<string, unknown>; blueprintUrl?: string; rawPrompt?: string | null },
  data?: Record<string, unknown>,
  userId?: string | null
): Promise<boolean> {
  let id: string
  const projectName =
    typeof idOrOpts === 'object'
      ? idOrOpts.projectName || ((idOrOpts.data as Record<string, unknown>).projectName as string | undefined)
      : undefined;

  if (typeof idOrOpts === 'object') {
    id = idOrOpts.id;
    userId = idOrOpts.userId || null;
    data = {
      ...idOrOpts.data,
      projectName: projectName,
      blueprintUrl: idOrOpts.blueprintUrl,
    };
  } else {
    id = idOrOpts;
  }
  if (!adminDb) {
    console.warn('[db] Supabase not configured — saveEstimate is a no-op')
    return false
  }

  try {
    const { error } = await adminDb.from('estimates').upsert({
      id,
      user_id: userId || null,
      project_name: projectName || (typeof data === 'object' && data ? (data.projectName as string | undefined) : undefined),
      raw_prompt: typeof idOrOpts === 'object' ? idOrOpts.rawPrompt : undefined,
      data,
      updated_at: new Date().toISOString(),
    })
    if (error) {
      console.error('[db] saveEstimate error:', error)
      return false
    }
    return true
  } catch (err) {
    console.error('[db] saveEstimate failed:', err)
    return false
  }
}

/**
 * Upsert a user profile.
 */
export async function upsertProfile(
  userId: string,
  email: string,
  metadata?: Record<string, unknown>
): Promise<void> {
  if (!adminDb) return
  try {
    await adminDb.from('profiles').upsert({
      id: userId,
      email,
      ...metadata,
      updated_at: new Date().toISOString(),
    })
  } catch (err) {
    console.error('[db] upsertProfile failed:', err)
  }
}

/**
 * Deduct credits from a user's balance.
 */
export async function deductCredits(
  userId: string,
  amount: number,
  reason?: string
): Promise<boolean> {
  if (!adminDb) return true // Allow in dev
  try {
    const { data, error } = await adminDb
      .from('profiles')
      .select('credits')
      .eq('id', userId)
      .single()

    if (error || !data) return false
    const currentCredits = data.credits || 0
    if (currentCredits < amount) return false

    await adminDb
      .from('profiles')
      .update({ credits: currentCredits - amount })
      .eq('id', userId)

    // Log the deduction
    await adminDb.from('credit_transactions').insert({
      user_id: userId,
      amount: -amount,
      reason: reason || 'estimate_generation',
      created_at: new Date().toISOString(),
    })

    return true
  } catch (err) {
    console.error('[db] deductCredits failed:', err)
    return false
  }
}
