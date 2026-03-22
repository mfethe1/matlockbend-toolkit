import { QuickBooksIntegration } from "@/components/quickbooks-integration";

export const metadata = {
  title: "Integrations — BuildBid",
  description: "Connect BuildBid to QuickBooks, PlanSwift, Bluebeam, and Procore.",
};

export default function IntegrationsPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <h1 className="mb-2 text-2xl font-bold text-gray-900">Integrations</h1>
      <p className="mb-8 text-gray-600">
        Connect your construction tools for seamless invoicing, cost import, and data sync.
      </p>

      <div className="space-y-4">
        {/* QuickBooks — live */}
        <QuickBooksIntegration />

        {/* Placeholders for other integrations */}
        <IntegrationPlaceholder
          name="PlanSwift"
          description="Import takeoff quantities and cost data from PlanSwift CSV exports."
          status="CSV import available"
        />
        <IntegrationPlaceholder
          name="Bluebeam Revu"
          description="Import markup measurements and quantities from Bluebeam Studio."
          status="CSV import available"
        />
        <IntegrationPlaceholder
          name="Procore"
          description="Sync projects, budgets, and RFIs with Procore."
          status="Coming soon"
        />
      </div>
    </main>
  );
}

function IntegrationPlaceholder({
  name,
  description,
  status,
}: {
  name: string;
  description: string;
  status: string;
}) {
  return (
    <article className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm opacity-75">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{name}</h3>
          <p className="mt-1 text-sm text-gray-600">{description}</p>
        </div>
        <span className="rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600">
          {status}
        </span>
      </div>
    </article>
  );
}
