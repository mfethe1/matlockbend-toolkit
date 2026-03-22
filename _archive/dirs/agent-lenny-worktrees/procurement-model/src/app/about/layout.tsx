import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "About BuildBid",
  description:
    "BuildBid is the AI-powered construction estimating platform built for commercial general contractors. Learn how we turn blueprints into defensible bids in under 2 minutes with 95% accuracy.",
  alternates: {
    canonical: "https://buildbid.app/about",
  },
  openGraph: {
    title: "About BuildBid | AI Construction Estimating",
    description:
      "Learn how BuildBid turns blueprints into defensible bids in under 2 minutes with 95% CAD-matched accuracy.",
    url: "https://buildbid.app/about",
  },
};

export default function AboutLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
