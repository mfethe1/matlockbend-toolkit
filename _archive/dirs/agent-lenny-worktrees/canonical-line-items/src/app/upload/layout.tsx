import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Upload Project Documents",
  description:
    "Upload plans, specs, photos, and CAD files to generate a review-ready draft estimate inside BuildBid.",
  alternates: {
    canonical: "https://buildbid.app/upload",
  },
  openGraph: {
    title: "Upload Blueprints | BuildBid AI Estimating",
    description:
      "Upload blueprints and get AI-generated construction estimates with spec conflict detection.",
    url: "https://buildbid.app/upload",
  },
};

export default function UploadLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
