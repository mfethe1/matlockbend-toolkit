import type { TradePackage } from "@/lib/trade-partitioning";

export type OutreachStatus = "sent" | "opened" | "responded";

export interface SubFilters {
  divisionCode: string;
  region?: string;
  typicalSubs: string[];
}

export interface InvitePayload {
  tradePackage: {
    divisionCode: string;
    divisionName: string;
    tradeLabel: string;
    subtotal: number;
    itemCount: number;
  };
  subFilters: SubFilters;
  outreach: Record<OutreachStatus, { at: string | null }>;
}

export interface InviteActionResult {
  payload: InvitePayload;
  persisted: InvitePayload[];
}

const OUTREACH_STORAGE_KEY = "bidcraft:trade-package-outreach";

export function createInvitePayload(pkg: TradePackage, subFilters?: Partial<SubFilters>): InvitePayload {
  return {
    tradePackage: {
      divisionCode: pkg.divisionCode,
      divisionName: pkg.divisionName,
      tradeLabel: pkg.tradeLabel,
      subtotal: pkg.subtotal,
      itemCount: pkg.itemCount,
    },
    subFilters: {
      divisionCode: subFilters?.divisionCode ?? pkg.divisionCode,
      region: subFilters?.region,
      typicalSubs: subFilters?.typicalSubs ?? pkg.typicalSubs,
    },
    outreach: {
      sent: { at: null },
      opened: { at: null },
      responded: { at: null },
    },
  };
}

export function isInvitePayload(value: unknown): value is InvitePayload {
  if (!value || typeof value !== "object") return false;
  const v = value as Partial<InvitePayload>;
  return !!(
    v.tradePackage &&
    typeof v.tradePackage.divisionCode === "string" &&
    typeof v.tradePackage.divisionName === "string" &&
    typeof v.tradePackage.tradeLabel === "string" &&
    typeof v.tradePackage.subtotal === "number" &&
    typeof v.tradePackage.itemCount === "number" &&
    v.subFilters &&
    typeof v.subFilters.divisionCode === "string" &&
    Array.isArray(v.subFilters.typicalSubs) &&
    v.outreach &&
    typeof v.outreach.sent?.at !== "undefined" &&
    typeof v.outreach.opened?.at !== "undefined" &&
    typeof v.outreach.responded?.at !== "undefined"
  );
}

export function persistOutreachPlaceholder(payload: InvitePayload, storage?: Storage): InvitePayload[] {
  if (!storage) return [payload];
  const raw = storage.getItem(OUTREACH_STORAGE_KEY);
  const current = raw ? safeParsePayloads(raw) : [];
  const next = [payload, ...current];
  storage.setItem(OUTREACH_STORAGE_KEY, JSON.stringify(next));
  return next;
}

function safeParsePayloads(raw: string): InvitePayload[] {
  try {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isInvitePayload);
  } catch {
    return [];
  }
}

export function createInviteSubsAction(
  pkg: TradePackage,
  deps?: {
    storage?: Storage;
    subFilters?: Partial<SubFilters>;
    onInviteCreated?: (result: InviteActionResult) => void;
  },
) {
  return () => {
    const payload = createInvitePayload(pkg, deps?.subFilters);
    const persisted = persistOutreachPlaceholder(payload, deps?.storage);
    deps?.onInviteCreated?.({ payload, persisted });
    return { payload, persisted };
  };
}
