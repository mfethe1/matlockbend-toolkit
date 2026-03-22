"use client";

import { createBrowserClient } from "@supabase/ssr";
import { Auth } from "@supabase/auth-ui-react";
import { ThemeSupa } from "@supabase/auth-ui-shared";
import type { Provider } from "@supabase/supabase-js";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AUTH_CALLBACK_PATH, getBrowserSafeSiteOrigin } from "@/lib/site-url";

const ALLOWED_PROVIDERS: Provider[] = [
  "google",
  "github",
  "azure",
  "discord",
  "facebook",
  "gitlab",
  "bitbucket",
  "twitter",
  "twitch",
  "apple",
  "linkedin",
  "spotify",
  "slack",
  "workos",
  "zoom",
  "fly",
  "notion",
  "keycloak",
  "figma",
  "kakao",
];

function parseAuthProviders(): Provider[] {
  const raw = process.env.NEXT_PUBLIC_AUTH_PROVIDERS;
  const parsed = raw
    ?.split(",")
    .map((p) => p.trim().toLowerCase())
    .filter((p): p is Provider => ALLOWED_PROVIDERS.includes(p as Provider));

  if (!parsed || parsed.length === 0) {
    return ["google"];
  }
  return parsed;
}

function getSafeNextPath(nextParam: string | null): string {
  if (!nextParam) return "/dashboard";
  if (!nextParam.startsWith("/")) return "/dashboard";
  if (nextParam.startsWith("//")) return "/dashboard";
  return nextParam;
}

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  const supabase = createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );

  const providers = useMemo(() => parseAuthProviders(), []);

  useEffect(() => {
    const searchParams = new URLSearchParams(window.location.search);
    const nextPath = getSafeNextPath(
      searchParams.get("next") || searchParams.get("redirectTo")
    );

    const { data: { subscription } } = supabase.auth.onAuthStateChange((event) => {
      if (event === "SIGNED_IN") {
        router.push(nextPath);
        router.refresh();
      }
    });

    if (searchParams.get("error") === "auth_callback") {
      setError("Failed to verify login. Please try again.");
    }

    return () => subscription.unsubscribe();
  }, [supabase, router]);

  const searchParams = typeof window !== "undefined"
    ? new URLSearchParams(window.location.search)
    : new URLSearchParams();
  const nextForCallback = getSafeNextPath(
    searchParams.get("next") || searchParams.get("redirectTo")
  );
  const redirectTo = `${getBrowserSafeSiteOrigin()}${AUTH_CALLBACK_PATH}?next=${encodeURIComponent(nextForCallback)}`;

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 relative overflow-hidden">
      {/* Background Grains/Glows */}
      <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20 pointer-events-none"></div>
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full max-w-[500px] h-[500px] bg-blue-600/10 blur-[120px] rounded-full pointer-events-none"></div>

      <div className="w-full max-w-md relative z-10">
        <div className="mb-12 text-center">
          <Link href="/" className="inline-flex items-center gap-2 mb-8 group">
             <img src="/logo.jpg" alt="BuildBid" className="w-10 h-10 rounded" />
             <span className="text-2xl font-bold text-white tracking-tight">BuildBid</span>
          </Link>
          <h1 className="text-3xl font-bold text-white mb-3">Welcome Back</h1>
          <p className="text-slate-400 font-light leading-relaxed">
            The bespoke platform for precision estimation.
          </p>
        </div>

        <div className="bg-slate-900/50 border border-white/5 backdrop-blur-xl p-8 rounded-2xl shadow-2xl">
          {error && (
            <div className="mb-6 p-4 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 text-sm font-medium flex items-center gap-2">
              <span>⚠️</span> {error}
            </div>
          )}

          <Auth
            supabaseClient={supabase}
            appearance={{
              theme: ThemeSupa,
              variables: {
                default: {
                  colors: {
                    brand: "#2563eb",
                    brandAccent: "#1d4ed8",
                    inputBackground: "rgba(255, 255, 255, 0.03)",
                    inputText: "white",
                    inputPlaceholder: "#64748b",
                    inputBorder: "rgba(255, 255, 255, 0.1)",
                    inputBorderHover: "rgba(255, 255, 255, 0.2)",
                    inputBorderFocus: "#2563eb",
                  },
                  radii: {
                    borderRadiusButton: "12px",
                  }
                },
              },
            }}
            providers={providers}
            redirectTo={redirectTo}
            theme="dark"
          />
        </div>

        <p className="mt-8 text-center text-slate-500 text-sm">
          Protected by BuildBid Enterprise Security.
        </p>
      </div>
    </div>
  );
}
