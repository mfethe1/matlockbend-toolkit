import { Metadata } from "next";

export const metadata: Metadata = {
  title: "BuildBid | Professional Construction Estimate",
  description: "Enterprise-grade construction estimation powered by AI",
};

export default function ShareLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
