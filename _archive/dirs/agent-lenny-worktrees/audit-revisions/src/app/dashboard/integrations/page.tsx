import { IntegrationCard } from "@/components/integration-card";
import { getIntegrationConnector, integrationProviders } from "@/lib/integrations";
import { createClient } from "@/utils/supabase/server";

const CATALOG: Record<string, { name: string; description: string }> = {
  quickbooks: {
    name: "QuickBooks Online",
    description: "Sync accounting data, vendors, bills, invoices, and estimate-to-invoice mapping.",
  },
  planswift: {
    name: "PlanSwift",
    description: "Import/export takeoff data and map estimate quantities to line items.",
  },
  bluebeam: {
    name: "Bluebeam Studio",
    description: "Manage sessions/documents and sync markup + measurement takeoff quantities.",
  },
  procore: {
    name: "Procore",
    description: "Sync projects, budgets, change orders, vendors, RFIs, and submittals.",
  },
};

export default async function IntegrationsDashboardPage() {
  const supabase = await createClient();
  const { data } = await supabase.auth.getUser();

  const statuses = data.user
    ? await Promise.all(
        integrationProviders.map(async (provider) => {
          const connector = getIntegrationConnector(provider);
          return { provider, status: await connector.healthCheck(data.user!.id) };
        })
      )
    : [];

  const statusByProvider = new Map(statuses.map((s) => [s.provider, s.status]));

  return (
    <div className="mx-auto max-w-[1200px] px-4 py-10 sm:px-6 lg:px-8">
      <h1 className="text-3xl font-bold text-gray-900">Integrations</h1>
      <p className="mt-2 text-gray-600">Connect BuildBid with your estimating, accounting, and project-management stack.</p>

      {!data.user ? (
        <div className="mt-8 rounded-lg border border-dashed border-gray-300 bg-gray-50 p-6 text-sm text-gray-700">
          Sign in to connect integrations.
        </div>
      ) : null}

      <div className="mt-8 grid gap-4 md:grid-cols-2">
        {integrationProviders.map((provider) => (
          <IntegrationCard
            key={provider}
            provider={provider}
            name={CATALOG[provider].name}
            description={CATALOG[provider].description}
            status={statusByProvider.get(provider)}
          />
        ))}
      </div>

      {integrationProviders.length === 0 ? (
        <div className="mt-6 rounded-lg border border-dashed border-gray-300 bg-white p-6 text-gray-600">No integrations configured yet.</div>
      ) : null}
    </div>
  );
}
