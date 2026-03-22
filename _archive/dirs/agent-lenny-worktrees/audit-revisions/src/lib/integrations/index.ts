import { IntegrationConnectorBase, IntegrationProvider } from "@/lib/integrations/connector-base";
import { QuickBooksConnector } from "@/lib/integrations/quickbooks";
import { PlanSwiftConnector } from "@/lib/integrations/planswift";
import { BluebeamConnector } from "@/lib/integrations/bluebeam";
import { ProcoreConnector } from "@/lib/integrations/procore";

const connectors: Record<IntegrationProvider, IntegrationConnectorBase> = {
  quickbooks: new QuickBooksConnector(),
  planswift: new PlanSwiftConnector(),
  bluebeam: new BluebeamConnector(),
  procore: new ProcoreConnector(),
};

export function isIntegrationProvider(value: string): value is IntegrationProvider {
  return value in connectors;
}

export function getIntegrationConnector(provider: string): IntegrationConnectorBase {
  if (!isIntegrationProvider(provider)) {
    throw new Error(`Unsupported provider: ${provider}`);
  }
  return connectors[provider];
}

export const integrationProviders = Object.keys(connectors) as IntegrationProvider[];
