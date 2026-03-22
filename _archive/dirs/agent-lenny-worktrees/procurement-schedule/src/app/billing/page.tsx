// Server Component — force-dynamic must live here (not in "use client" files)
export const dynamic = "force-dynamic";
export const revalidate = 0;

import BillingClient from "./BillingClient";

export default function BillingPage() {
  return <BillingClient />;
}
