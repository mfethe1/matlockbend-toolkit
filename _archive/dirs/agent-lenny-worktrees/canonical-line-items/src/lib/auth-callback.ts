import { type NextRequest } from "next/server";
import { getConfiguredSiteOrigin } from "./site-url";

export function getSafeCallbackOrigin(_request: NextRequest): string {
  // Hard safety: all callback redirects use configured public site origin only.
  return getConfiguredSiteOrigin();
}
