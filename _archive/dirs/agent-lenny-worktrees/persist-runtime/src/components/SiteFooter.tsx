import Link from "next/link";

const footerLinks = [
  { href: "/for-general-contractors", label: "For GCs" },
  { href: "/for-subcontractors", label: "For Subs" },
  { href: "/faq", label: "FAQ" },
  { href: "/security", label: "Security" },
  { href: "/privacy", label: "Privacy" },
  { href: "/terms", label: "Terms" },
];

export default function SiteFooter() {
  return (
    <footer className="border-t border-white/5 bg-slate-950/80">
      <div className="mx-auto flex max-w-7xl flex-col gap-6 px-6 py-10 text-sm text-slate-400 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="font-semibold text-slate-100">BuildBid</p>
          <p className="mt-1 max-w-xl text-slate-500">
            Review-first estimating software for construction teams. Upload plans, generate a draft, and verify before you send.
          </p>
        </div>

        <div className="flex flex-wrap gap-x-5 gap-y-2">
          {footerLinks.map((link) => (
            <Link key={link.href} href={link.href} className="transition-colors hover:text-white">
              {link.label}
            </Link>
          ))}
        </div>
      </div>
    </footer>
  );
}
