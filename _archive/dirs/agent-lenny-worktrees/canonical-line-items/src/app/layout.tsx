import type { Metadata } from "next";
import Navbar from "@/components/Navbar";
import GoogleAnalytics from "@/components/GoogleAnalytics";
import "./globals.css";

const siteUrl = "https://buildbid.app";

export const metadata: Metadata = {
  metadataBase: new URL(siteUrl),
  title: {
    template: "%s | BuildBid",
    default: "BuildBid — Review-First Construction Estimating",
  },
  description:
    "Upload plans, specs, and bid documents to generate review-ready construction estimates, share cleaner proposal outputs, and catch scope issues earlier.",
  keywords: [
    "construction estimating software",
    "construction bid software",
    "blueprint estimate",
    "general contractor estimating",
    "subcontractor estimating",
    "construction proposal software",
    "AI takeoff",
    "review-first estimating",
  ],
  authors: [{ name: "BuildBid", url: siteUrl }],
  creator: "BuildBid",
  publisher: "BuildBid Enterprise",
  icons: {
    icon: "/buildbid-logo.jpg",
    apple: "/buildbid-logo.jpg",
  },
  openGraph: {
    type: "website",
    locale: "en_US",
    url: siteUrl,
    siteName: "BuildBid",
    title: "BuildBid — Review-First Construction Estimating",
    description:
      "Generate draft estimates from project documents, review scope flags, and move faster toward customer-ready bid packages.",
    images: [
      {
        url: "/buildbid-logo.jpg",
        width: 1200,
        height: 630,
        alt: "BuildBid construction estimating workflow",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "BuildBid — Review-First Construction Estimating",
    description:
      "Upload project documents, generate a draft estimate, review flags, and export cleaner bid outputs.",
    images: ["/buildbid-logo.jpg"],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-video-preview": -1,
      "max-image-preview": "large",
      "max-snippet": -1,
    },
  },
  alternates: {
    canonical: siteUrl,
  },
  category: "technology",
};

const jsonLd = {
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  name: "BuildBid",
  applicationCategory: "BusinessApplication",
  operatingSystem: "Web",
  url: siteUrl,
  description:
    "Review-first construction estimating software for general contractors, subcontractors, and preconstruction teams.",
  audience: [
    { "@type": "Audience", audienceType: "General contractors" },
    { "@type": "Audience", audienceType: "Subcontractors" },
    { "@type": "Audience", audienceType: "Preconstruction teams" },
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark selection:bg-blue-500/30">
      <head>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
      </head>
      <body className="bg-slate-950 text-slate-50 antialiased font-sans">
        <GoogleAnalytics />
        <Navbar />
        <main>{children}</main>
      </body>
    </html>
  );
}
