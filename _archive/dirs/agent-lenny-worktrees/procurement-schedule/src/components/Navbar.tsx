"use client";

import { useEffect, useState, useRef } from "react";
import { supabase } from "@/lib/supabase";
import Image from "next/image";
import Link from "next/link";
import { useRouter, usePathname } from "next/navigation";

const publicLinks = [
  { href: "/for-general-contractors", label: "For GCs" },
  { href: "/for-subcontractors", label: "For Subs" },
  { href: "/faq", label: "FAQ" },
  { href: "/security", label: "Security" },
];

export default function Navbar() {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<any>(null);
  const [credits, setCredits] = useState<number | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      setUser(session?.user ?? null);
      if (session?.user) fetchCredits(session.user.id);
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setUser(session?.user ?? null);
      if (session?.user) fetchCredits(session.user.id);
      else setCredits(null);
    });

    return () => subscription.unsubscribe();
  }, []);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const fetchCredits = async (userId: string) => {
    const { data } = await supabase
      .from("profiles")
      .select("credits")
      .eq("id", userId)
      .single();
    if (data) setCredits(data.credits);
  };

  const handleSignOut = async () => {
    setMenuOpen(false);
    await supabase.auth.signOut();
    router.push("/");
    router.refresh();
  };

  const avatarLetter = user?.email?.[0]?.toUpperCase() ?? "?";

  return (
    <nav className="sticky top-0 z-50 border-b border-white/5 bg-slate-950/95 backdrop-blur-xl shadow-[0_1px_0_rgba(255,255,255,0.04)]">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex h-16 justify-between">
          <div className="flex items-center">
            <Link href={user ? "/dashboard" : "/"} className="group flex flex-shrink-0 items-center gap-2">
              <Image
                src="/buildbid-logo.jpg"
                alt="BuildBid"
                width={32}
                height={32}
                className="h-8 w-8 rounded object-cover ring-1 ring-blue-500/40"
              />
              <span className="text-xl font-bold tracking-tight text-white">BuildBid</span>
            </Link>

            {user ? (
              <div className="ml-10 hidden items-center gap-6 text-sm font-medium text-slate-400 md:flex">
                <Link href="/dashboard" className={`transition-colors hover:text-white ${pathname === "/dashboard" ? "text-white" : ""}`}>Dashboard</Link>
                <Link href="/upload" className={`transition-colors hover:text-white ${pathname === "/upload" ? "text-white" : ""}`}>New Estimate</Link>
                <Link href="/world" className={`transition-colors hover:text-white ${pathname === "/world" ? "text-white" : ""}`}>🌍 World Model</Link>
                <Link href="/analytics" className={`transition-colors hover:text-white ${pathname === "/analytics" ? "text-white" : ""}`}>📊 Analytics</Link>
                <Link href="/billing" className={`transition-colors hover:text-white ${pathname === "/billing" ? "text-white" : ""}`}>Billing</Link>
              </div>
            ) : (
              <div className="ml-8 hidden items-center gap-6 text-sm font-medium text-slate-400 md:flex">
                {publicLinks.map((link) => (
                  <Link
                    key={link.href}
                    href={link.href}
                    className={`transition-colors hover:text-white ${pathname === link.href ? "text-white" : ""}`}
                  >
                    {link.label}
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-4">
            {user ? (
              <>
                <Link href="/billing" className="group flex items-center gap-2 rounded-full border border-blue-500/20 bg-blue-500/10 px-3 py-1.5 transition-all hover:bg-blue-500/20">
                  <span className="text-[10px] font-bold uppercase tracking-widest text-blue-400">Credits</span>
                  <span className="text-sm font-bold text-blue-100">{credits !== null ? credits : "–"}</span>
                  <span className="text-xs text-blue-500 transition-transform group-hover:translate-x-0.5">+</span>
                </Link>

                <div className="relative" ref={menuRef}>
                  <button
                    onClick={() => setMenuOpen((o) => !o)}
                    className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-600 text-sm font-bold text-white transition-colors hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 focus:ring-offset-slate-950"
                    aria-label="Account menu"
                  >
                    {avatarLetter}
                  </button>

                  {menuOpen && (
                    <div className="absolute right-0 z-50 mt-2 w-60 rounded-xl border border-white/10 bg-slate-900 py-1 shadow-xl shadow-black/40">
                      <div className="border-b border-white/5 px-4 py-3">
                        <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Signed in as</p>
                        <p className="mt-0.5 truncate text-sm font-medium text-white">{user.email}</p>
                      </div>

                      <div className="py-1">
                        <Link href="/dashboard" onClick={() => setMenuOpen(false)} className="flex items-center gap-3 px-4 py-2 text-sm text-slate-300 transition-colors hover:bg-white/5 hover:text-white">
                          <span>📊</span> Dashboard
                        </Link>
                        <Link href="/upload" onClick={() => setMenuOpen(false)} className="flex items-center gap-3 px-4 py-2 text-sm text-slate-300 transition-colors hover:bg-white/5 hover:text-white">
                          <span>📄</span> New Estimate
                        </Link>
                        <Link href="/analytics" onClick={() => setMenuOpen(false)} className="flex items-center gap-3 px-4 py-2 text-sm text-slate-300 transition-colors hover:bg-white/5 hover:text-white">
                          <span>📊</span> Analytics
                        </Link>
                        <Link href="/billing" onClick={() => setMenuOpen(false)} className="flex items-center gap-3 px-4 py-2 text-sm text-slate-300 transition-colors hover:bg-white/5 hover:text-white">
                          <span>💳</span> Billing &amp; Credits
                        </Link>
                      </div>

                      <div className="border-t border-white/5 py-1">
                        <button
                          onClick={handleSignOut}
                          className="flex w-full items-center gap-3 px-4 py-2 text-sm text-red-400 transition-colors hover:bg-red-500/5 hover:text-red-300"
                        >
                          <span>🚪</span> Sign Out
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </>
            ) : (
              <div className="flex items-center gap-3">
                <Link
                  href="/login"
                  className="hidden rounded-xl px-4 py-2.5 text-sm font-semibold text-slate-300 transition-colors hover:text-white sm:inline-flex"
                >
                  Sign In
                </Link>
                <Link
                  href="/upload"
                  className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-bold text-white transition-all hover:bg-blue-700 shadow-[0_0_20px_rgba(37,99,235,0.2)]"
                >
                  Start Estimate
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
