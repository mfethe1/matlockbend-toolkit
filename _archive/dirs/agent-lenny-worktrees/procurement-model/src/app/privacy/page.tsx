import type { Metadata } from "next";
import Link from "next/link";
import SiteFooter from "@/components/SiteFooter";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description: "Plain-language privacy information for BuildBid, including what data is collected, how uploads are used, and where third-party processors are involved.",
};

const sections = [
  {
    title: "What BuildBid collects",
    body: [
      "Account details such as your email address and profile information when you sign in.",
      "Project documents and files you upload, including plans, specs, images, and other estimate-related materials.",
      "Estimate records, exports, and share-link activity generated inside the product.",
      "Billing-related records needed to manage subscriptions or credit purchases. Payment card handling is performed by Stripe, not stored directly by BuildBid.",
    ],
  },
  {
    title: "Why the data is used",
    body: [
      "To process uploads, generate draft estimates, and support ongoing review or export workflows.",
      "To maintain account history, billing state, and connected product functionality such as sharing or collaboration features.",
      "To investigate errors, improve product reliability, and monitor misuse or abuse of the service.",
    ],
  },
  {
    title: "Third-party services involved today",
    body: [
      "BuildBid currently relies on third-party infrastructure such as Supabase for authentication/data storage, cloud object storage for uploaded files, and Stripe for billing flows.",
      "If you connect external tools such as QuickBooks, Outlook, or Procore, BuildBid may store connection tokens or related metadata needed to complete the requested integration flow.",
    ],
  },
  {
    title: "Document retention and deletion",
    body: [
      "Uploaded files and estimate records may remain stored so the product can preserve project history, exports, and shared views.",
      "Retention periods may change as the product matures. If you need deletion or account cleanup, contact the BuildBid team before assuming data has been purged.",
    ],
  },
  {
    title: "What BuildBid does not promise",
    body: [
      "This page does not claim certification, regulatory attestation, or compliance status beyond what is actually documented elsewhere.",
      "BuildBid is estimating software, not legal advice, contract advice, or a substitute for professional review of project documents.",
    ],
  },
];

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-50">
      <main className="mx-auto max-w-4xl px-6 py-16">
        <div className="rounded-3xl border border-white/5 bg-slate-900/70 p-8 shadow-xl sm:p-10">
          <p className="text-sm font-bold uppercase tracking-[0.24em] text-blue-400">Privacy</p>
          <h1 className="mt-4 text-4xl font-bold tracking-tight text-white">BuildBid privacy policy</h1>
          <p className="mt-4 max-w-3xl leading-7 text-slate-300">
            This is the plain-language version of how BuildBid currently handles customer data. It is written to be readable by contractors, operations teams, and counsel doing early diligence.
          </p>

          <div className="mt-10 space-y-8">
            {sections.map((section) => (
              <section key={section.title} className="rounded-2xl border border-white/5 bg-white/[0.03] p-6">
                <h2 className="text-2xl font-semibold text-white">{section.title}</h2>
                <ul className="mt-4 space-y-3 text-slate-300">
                  {section.body.map((item) => (
                    <li key={item} className="flex gap-3 leading-7">
                      <span className="mt-2 h-2 w-2 rounded-full bg-blue-400" />
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          </div>

          <div className="mt-10 rounded-2xl border border-amber-500/20 bg-amber-500/10 p-5 text-sm leading-7 text-amber-100">
            If your company needs a signed DPA, a formal security questionnaire, or account-specific deletion handling, do not infer that it already exists from marketing copy. Ask for the current operating details directly.
          </div>

          <div className="mt-8 flex flex-wrap gap-5 text-sm font-semibold">
            <Link href="/security" className="text-blue-400 hover:text-blue-300">
              Review security information →
            </Link>
            <Link href="/terms" className="text-blue-400 hover:text-blue-300">
              Review terms of use →
            </Link>
          </div>
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
