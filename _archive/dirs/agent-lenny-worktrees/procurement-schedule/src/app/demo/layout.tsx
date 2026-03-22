import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Live Demo",
  description:
    "Try BuildBid's AI construction estimating platform live. Upload a blueprint or use our sample project to see automated takeoff, 3D visualization, and instant bid generation.",
  alternates: {
    canonical: "https://buildbid.app/demo",
  },
  openGraph: {
    title: "BuildBid Live Demo | Try AI Construction Estimating",
    description:
      "See automated blueprint takeoff, 3D model generation, and instant bid creation in action.",
    url: "https://buildbid.app/demo",
  },
};

export default function DemoLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <>{children}</>;
}
