import Link from "next/link";
import { redirect } from "next/navigation";
import { createClient } from "@/utils/supabase/server";
import { DeleteProjectButton } from "@/components/dashboard/delete-project-button";
import { ONBOARDING_SAMPLE_DESCRIPTION } from "@/lib/onboarding";
import { DashboardClient } from "@/components/dashboard/dashboard-client";

type EstimateRow = {
  id: string;
  project_name: string;
  status: "processing" | "review" | "finalized";
  created_at: string;
  updated_at: string;
  data?: {
    onboardingDescription?: string;
    subtotal?: number;
    totalCost?: number;
    markup?: number;
    lineItems?: Array<{ totalCost?: number }>;
    meta?: {
      isOnboardingSample?: boolean;
    };
  } | null;
};

function getEstimateTotal(row: EstimateRow): number {
  const data = row.data;
  if (!data) return 0;
  // Try subtotal with markup first
  if (data.subtotal && data.markup) {
    return Math.round(data.subtotal * (1 + data.markup / 100));
  }
  if (data.totalCost) return Math.round(data.totalCost);
  if (data.subtotal) return Math.round(data.subtotal);
  // Sum line items as fallback
  if (data.lineItems?.length) {
    return Math.round(data.lineItems.reduce((sum, li) => sum + (li.totalCost ?? 0), 0));
  }
  return 0;
}

export default async function DashboardProjectsPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login?redirectTo=/dashboard");
  }

  const { data: estimates, error } = await supabase
    .from("estimates")
    .select("id, project_name, status, created_at, updated_at, data")
    .eq("user_id", user.id)
    .order("created_at", { ascending: false })
    .limit(100);

  const rows = ((estimates ?? []) as EstimateRow[]).map((row) => ({
    ...row,
    totalBid: getEstimateTotal(row),
  }));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 min-h-[calc(100vh-64px)] bg-[#0A0C10]">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between mb-10">
        <div>
          <h1 className="text-4xl font-extrabold text-white tracking-tight">Projects</h1>
          <p className="text-gray-400 mt-2 text-lg">Your estimates and bid drafts.</p>
        </div>
        <Link
          href="/upload"
          className="inline-flex items-center justify-center rounded-lg bg-blue-600 px-6 py-3 text-white font-bold text-sm hover:bg-blue-500 transition-colors shadow-lg shadow-blue-900/20"
        >
          + New Estimate
        </Link>
      </div>

      {/* Onboarding Banner */}
      {rows.some((r) => r.data?.meta?.isOnboardingSample) && (
        <div className="mb-8 rounded-xl border border-blue-500/20 bg-blue-900/10 p-6 flex gap-4">
          <div className="text-2xl">👋</div>
          <div>
            <h3 className="text-blue-400 font-bold text-lg mb-2">Welcome to BuildBid — here&apos;s how to get started</h3>
            <ol className="list-decimal list-inside text-blue-200/80 space-y-1.5 text-sm marker:text-blue-500">
              <li>Open the example project below — explore line items, confidence scores, and trade breakdown.</li>
              <li>Try editing — click any quantity or use the chat panel to say &quot;reduce concrete by 10%&quot;.</li>
              <li>Export a proposal — hit Export → PDF to see what a client receives.</li>
              <li>Upload your own plans — drop any PDF blueprint and get a full estimate in under 2 minutes.</li>
              <li>Delete the example when ready — click the trash icon next to the project below.</li>
            </ol>
          </div>
        </div>
      )}

      {error ? (
        <div className="rounded-xl border border-red-500/20 bg-red-900/10 p-6 text-red-400 font-medium">
          Could not load projects. Please refresh.
        </div>
      ) : rows.length === 0 ? (
        <div className="rounded-xl border border-gray-800 bg-gray-900/50 p-12 text-center">
          <h2 className="text-2xl font-bold text-gray-200">No projects yet</h2>
          <p className="text-gray-400 mt-3 text-lg">Upload your plans to generate your first estimate.</p>
          <Link href="/upload" className="inline-block mt-6 text-blue-400 font-medium hover:text-blue-300 transition-colors">
            Upload plans →
          </Link>
        </div>
      ) : (
        <DashboardClient rows={rows} />
      )}
    </div>
  );
}
