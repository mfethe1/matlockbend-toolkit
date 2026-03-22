import { createBrowserClient } from "@supabase/ssr";

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!;
const supabaseAnonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!;

// Use createBrowserClient so auth tokens + PKCE code verifier
// are stored in cookies (readable server-side) instead of localStorage
export const supabase = createBrowserClient(supabaseUrl, supabaseAnonKey);
