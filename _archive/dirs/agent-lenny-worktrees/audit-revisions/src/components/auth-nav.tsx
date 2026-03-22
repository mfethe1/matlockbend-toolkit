'use client'

import Link from 'next/link'
import { useEffect, useMemo, useState } from 'react'
import { createBrowserClient } from '@supabase/ssr'
import type { User } from '@supabase/supabase-js'

export default function AuthNav() {
  const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL ?? ''
  const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY ?? ''
  const isSupabaseConfigured = /^https?:\/\//.test(supabaseUrl) && !!supabaseAnonKey

  const supabase = useMemo(
    () => (isSupabaseConfigured ? createBrowserClient(supabaseUrl, supabaseAnonKey) : null),
    [isSupabaseConfigured, supabaseAnonKey, supabaseUrl]
  )

  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    if (!supabase) return

    supabase.auth.getUser().then(({ data }) => setUser(data.user ?? null))
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async () => {
      const { data } = await supabase.auth.getUser()
      setUser(data.user ?? null)
    })

    return () => subscription.unsubscribe()
  }, [supabase])

  async function handleSignOut() {
    if (!supabase) return
    await supabase.auth.signOut()
    window.location.href = '/'
  }

  return (
    <header className="w-full border-b border-gray-200 bg-white/90 backdrop-blur sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3 flex items-center justify-between">
        <Link href="/" className="font-bold text-lg text-gray-900">
          Build<span className="text-blue-600">Bid</span>
        </Link>

        <nav className="flex items-center gap-3">
          <Link href="/upload" className="text-sm font-medium text-gray-700 hover:text-blue-600">
            Upload
          </Link>
          {user ? (
            <>
              <Link
                href="/dashboard"
                className="px-3 py-2 rounded-md text-sm font-semibold bg-blue-600 text-white hover:bg-blue-700"
              >
                Account
              </Link>
              <button
                onClick={handleSignOut}
                className="px-3 py-2 rounded-md text-sm font-medium border border-gray-300 text-gray-700 hover:bg-gray-50"
              >
                Sign out
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="px-3 py-2 rounded-md text-sm font-semibold bg-gray-900 text-white hover:bg-black"
            >
              Sign in
            </Link>
          )}
        </nav>
      </div>
    </header>
  )
}
