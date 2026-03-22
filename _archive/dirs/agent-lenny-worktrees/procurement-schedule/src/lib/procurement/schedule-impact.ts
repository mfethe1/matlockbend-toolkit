import type {
  Estimate,
  LineItem,
  ProcurementClass,
  ProcurementScheduleAnalysis,
  ProcurementScheduleImpact,
  ScheduleCriticality,
} from "@/types/estimate";

const DAY_MS = 24 * 60 * 60 * 1000;
const DEFAULT_PROJECT_DURATION_DAYS = 120;
const DEFAULT_LONG_LEAD_THRESHOLD_DAYS = 45;

type ProcurementRule = {
  id: string;
  pattern: RegExp;
  procurementClass: ProcurementClass;
  fabricationDurationDays: number;
  shippingDurationDays: number;
  onsiteNeedOffsetRatio: number;
  approvalBufferDays: number;
  receivingBufferDays: number;
  assumptionsApplied: string[];
  baseActions: string[];
};

const RULES: ProcurementRule[] = [
  {
    id: "switchgear-and-power-equipment",
    pattern: /switchgear|transformer|generator|mcc|motor control center|distribution panel/i,
    procurementClass: "equipment",
    fabricationDurationDays: 140,
    shippingDurationDays: 28,
    onsiteNeedOffsetRatio: 0.2,
    approvalBufferDays: 14,
    receivingBufferDays: 5,
    assumptionsApplied: [
      "Power equipment defaults to a long fabrication queue due to utility coordination and factory slotting.",
      "Approval buffer assumes owner/engineer review plus one comment cycle.",
    ],
    baseActions: [
      "Issue an early-release package for power equipment to reserve factory capacity.",
      "Lock approved manufacturer and serial submittal path before structural rough-in.",
    ],
  },
  {
    id: "hvac-major-equipment",
    pattern: /rtu|roof ?top unit|chiller|air handler|ahu|cooling tower|boiler|vrf|vav/i,
    procurementClass: "equipment",
    fabricationDurationDays: 110,
    shippingDurationDays: 21,
    onsiteNeedOffsetRatio: 0.28,
    approvalBufferDays: 10,
    receivingBufferDays: 4,
    assumptionsApplied: [
      "Major HVAC equipment requires factory build plus controls and accessories packaging.",
    ],
    baseActions: [
      "Preorder major HVAC equipment under an early-release authorization.",
      "Tie controls/BAS scope to equipment PO so integration does not slip turnover.",
    ],
  },
  {
    id: "structural-steel",
    pattern: /structural steel|steel joist|bar joist|metal deck|truss/i,
    procurementClass: "material",
    fabricationDurationDays: 75,
    shippingDurationDays: 14,
    onsiteNeedOffsetRatio: 0.22,
    approvalBufferDays: 10,
    receivingBufferDays: 3,
    assumptionsApplied: [
      "Structural steel assumes detailing, shop drawings, and fab queue lead time.",
    ],
    baseActions: [
      "Release steel package immediately after design freeze.",
      "Require shop drawing turnaround milestones in the fabrication contract.",
    ],
  },
  {
    id: "enclosure-custom-openings",
    pattern: /window|storefront|curtain wall|door frame|hollow metal|glazing/i,
    procurementClass: "material",
    fabricationDurationDays: 70,
    shippingDurationDays: 21,
    onsiteNeedOffsetRatio: 0.35,
    approvalBufferDays: 10,
    receivingBufferDays: 3,
    assumptionsApplied: [
      "Custom openings assume field verify + fabrication after approved submittals.",
    ],
    baseActions: [
      "Advance field measurement and submittal approvals to protect dry-in milestone.",
      "Split commodity hardware from custom opening packages when possible.",
    ],
  },
  {
    id: "finishes-and-fixtures",
    pattern: /casework|millwork|lighting fixture|plumbing fixture|specialty fixture|equipment support/i,
    procurementClass: "supply",
    fabricationDurationDays: 50,
    shippingDurationDays: 14,
    onsiteNeedOffsetRatio: 0.65,
    approvalBufferDays: 7,
    receivingBufferDays: 2,
    assumptionsApplied: [
      "Fixtures and finish packages can often be staged later but still need approval lead time.",
    ],
    baseActions: [
      "Bundle repetitive fixtures under a master PO to reduce fragmented releases.",
      "Coordinate storage/staging plan before bulk deliveries.",
    ],
  },
];

const DEFAULT_RULE: ProcurementRule = {
  id: "generic-procurement",
  pattern: /.*/,
  procurementClass: "material",
  fabricationDurationDays: 30,
  shippingDurationDays: 7,
  onsiteNeedOffsetRatio: 0.5,
  approvalBufferDays: 7,
  receivingBufferDays: 2,
  assumptionsApplied: [
    "Used fallback procurement durations because no category-specific long-lead rule matched.",
  ],
  baseActions: [
    "Confirm vendor lead time and update this item with real quotes once available.",
  ],
};

const GENERIC_PROCUREMENT_HINT = /equipment|material|supply|fixture|panel|pump|steel|window|door|switchgear|transformer|generator|hvac|unit|truss|deck|glass|millwork|casework/i;

export type ProcurementScheduleOptions = {
  referenceDate?: string | Date;
  longLeadThresholdDays?: number;
};

function normalizeDate(value: string | Date | undefined | null): Date | null {
  if (!value) return null;

  if (value instanceof Date) {
    if (Number.isNaN(value.getTime())) return null;
    return new Date(Date.UTC(value.getUTCFullYear(), value.getUTCMonth(), value.getUTCDate()));
  }

  const trimmed = value.trim();
  if (!trimmed) return null;

  const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/;
  const match = trimmed.match(dateOnly);
  if (match) {
    const y = Number(match[1]);
    const m = Number(match[2]) - 1;
    const d = Number(match[3]);
    const utc = new Date(Date.UTC(y, m, d));
    return Number.isNaN(utc.getTime()) ? null : utc;
  }

  const parsed = new Date(trimmed);
  if (Number.isNaN(parsed.getTime())) return null;
  return new Date(Date.UTC(parsed.getUTCFullYear(), parsed.getUTCMonth(), parsed.getUTCDate()));
}

function formatDate(value: Date): string {
  return value.toISOString().slice(0, 10);
}

function addDays(date: Date, days: number): Date {
  const next = new Date(date.getTime());
  next.setUTCDate(next.getUTCDate() + Math.round(days));
  return next;
}

function diffInDays(from: Date, to: Date): number {
  return Math.floor((to.getTime() - from.getTime()) / DAY_MS);
}

function buildItemText(item: Pick<LineItem, "category" | "description">): string {
  return `${item.category || ""} ${item.description || ""}`.toLowerCase();
}

function inferProcurementClass(item: Pick<LineItem, "category" | "description">): ProcurementClass {
  const text = buildItemText(item);
  if (/switchgear|transformer|generator|boiler|chiller|air handler|ahu|rtu|equipment/.test(text)) {
    return "equipment";
  }
  if (/fixture|casework|millwork|hardware|controls/.test(text)) {
    return "supply";
  }
  return "material";
}

function findRule(item: Pick<LineItem, "category" | "description">): ProcurementRule | null {
  const text = buildItemText(item);
  for (const rule of RULES) {
    if (rule.pattern.test(text)) {
      return rule;
    }
  }
  if (GENERIC_PROCUREMENT_HINT.test(text)) {
    return {
      ...DEFAULT_RULE,
      procurementClass: inferProcurementClass(item),
    };
  }
  return null;
}

function severityRank(level: ScheduleCriticality): number {
  if (level === "critical") return 0;
  if (level === "high") return 1;
  if (level === "medium") return 2;
  return 3;
}

function criticalityFromFloat(floatDays: number): ScheduleCriticality {
  if (floatDays < 0) return "critical";
  if (floatDays <= 7) return "high";
  if (floatDays <= 21) return "medium";
  return "low";
}

function buildImpactSummary(impact: {
  description: string;
  mustReleaseBy: string;
  neededOnSiteBy: string;
  floatDays: number;
  scheduleCriticality: ScheduleCriticality;
  totalLeadDurationDays: number;
}): string {
  const status =
    impact.floatDays < 0
      ? `${Math.abs(impact.floatDays)} days late against release date`
      : `${impact.floatDays} days of release float`;

  return `${impact.description}: release by ${impact.mustReleaseBy} to land on site by ${impact.neededOnSiteBy} (${impact.totalLeadDurationDays} day lead, ${status}, ${impact.scheduleCriticality} risk).`;
}

function buildRecommendedActions(
  criticality: ScheduleCriticality,
  ruleActions: string[],
  procurementClass: ProcurementClass
): string[] {
  const actions = new Set<string>(ruleActions);

  if (criticality === "critical") {
    actions.add("Convert to immediate early-release PO flow and escalate vendor expediting today.");
    actions.add("Flag probable schedule impact for potential change-order and owner notice.");
  } else if (criticality === "high") {
    actions.add("Lock commercial terms now and issue preordering authorization before float collapses.");
  } else if (criticality === "medium") {
    actions.add("Track this item weekly in procurement meetings until approvals and release are complete.");
  } else {
    actions.add("Monitor lead time monthly and reconfirm with supplier before releasing dependent trades.");
  }

  if (procurementClass === "equipment") {
    actions.add("Use a vendor contract with explicit fabrication milestones and delivery damages language.");
  }
  if (procurementClass === "material") {
    actions.add("Include fabrication and shipment checkpoints in subcontract terms.");
  }
  if (procurementClass === "supply") {
    actions.add("Bundle repetitive supply items under one contract to reduce fragmented releases.");
  }

  return [...actions];
}

function resolveTimeline(
  estimate: Pick<Estimate, "createdAt" | "scheduleStartDate" | "scheduleEndDate" | "actualStartDate" | "actualEndDate">,
  referenceDate: Date
): {
  projectStart: Date;
  projectEnd: Date;
  durationDays: number;
  assumedStartDate: boolean;
  assumedEndDate: boolean;
  assumptions: string[];
} {
  const startFromSchedule = normalizeDate(estimate.scheduleStartDate);
  const startFromActual = normalizeDate(estimate.actualStartDate);
  const startFromCreated = normalizeDate(estimate.createdAt);

  const projectStart = startFromSchedule || startFromActual || startFromCreated || referenceDate;
  const assumedStartDate = !startFromSchedule && !startFromActual;

  const endFromSchedule = normalizeDate(estimate.scheduleEndDate);
  const endFromActual = normalizeDate(estimate.actualEndDate);

  let projectEnd = endFromSchedule || endFromActual;
  let assumedEndDate = false;

  if (!projectEnd || projectEnd <= projectStart) {
    projectEnd = addDays(projectStart, DEFAULT_PROJECT_DURATION_DAYS);
    assumedEndDate = true;
  }

  const durationDays = Math.max(1, diffInDays(projectStart, projectEnd));
  const assumptions: string[] = [];

  if (assumedStartDate) {
    assumptions.push("Project start date defaulted to estimate createdAt (or reference date if createdAt missing).");
  }
  if (assumedEndDate) {
    assumptions.push(`Project end date defaulted to ${DEFAULT_PROJECT_DURATION_DAYS} days after start due to missing/invalid schedule end.`);
  }

  return {
    projectStart,
    projectEnd,
    durationDays,
    assumedStartDate,
    assumedEndDate,
    assumptions,
  };
}

function normalizeLineItems(lineItems: Estimate["lineItems"] | undefined): LineItem[] {
  if (!Array.isArray(lineItems)) return [];
  return lineItems.filter((item): item is LineItem => !!item && typeof item === "object");
}

function toImpact(
  item: LineItem,
  rule: ProcurementRule,
  timeline: ReturnType<typeof resolveTimeline>,
  referenceDate: Date,
  longLeadThresholdDays: number
): ProcurementScheduleImpact {
  const totalLeadDurationDays = rule.fabricationDurationDays + rule.shippingDurationDays;
  const neededOffset = Math.max(0, Math.min(timeline.durationDays, Math.round(timeline.durationDays * rule.onsiteNeedOffsetRatio)));
  const neededOnSiteDate = addDays(timeline.projectStart, neededOffset);
  const mustReleaseDate = addDays(
    neededOnSiteDate,
    -(totalLeadDurationDays + rule.receivingBufferDays)
  );
  const approvalDeadlineDate = addDays(mustReleaseDate, -rule.approvalBufferDays);

  const floatDays = diffInDays(referenceDate, mustReleaseDate);
  const scheduleCriticality = criticalityFromFloat(floatDays);
  const isLongLead = totalLeadDurationDays >= longLeadThresholdDays;

  const impact: ProcurementScheduleImpact = {
    lineItemId: item.id,
    category: item.category,
    description: item.description,
    procurementClass: rule.procurementClass,
    ruleId: rule.id,
    isLongLead,
    fabricationDurationDays: rule.fabricationDurationDays,
    shippingDurationDays: rule.shippingDurationDays,
    totalLeadDurationDays,
    neededOnSiteBy: formatDate(neededOnSiteDate),
    mustReleaseBy: formatDate(mustReleaseDate),
    approvalDeadline: formatDate(approvalDeadlineDate),
    floatDays,
    scheduleCriticality,
    impactSummary: "",
    recommendedActions: buildRecommendedActions(scheduleCriticality, rule.baseActions, rule.procurementClass),
    assumptionsApplied: [...rule.assumptionsApplied],
  };

  impact.impactSummary = buildImpactSummary(impact);
  return impact;
}

function topLevelSummary(longLeadItems: ProcurementScheduleImpact[]): string {
  if (longLeadItems.length === 0) {
    return "No long-lead procurement items were detected from current estimate line items.";
  }

  const critical = longLeadItems.filter((item) => item.scheduleCriticality === "critical").length;
  const high = longLeadItems.filter((item) => item.scheduleCriticality === "high").length;

  if (critical > 0) {
    return `${critical} long-lead item(s) are already past must-release dates. Immediate early-release and expediting actions are required.`;
  }

  if (high > 0) {
    return `${high} long-lead item(s) are in high-risk float windows (≤7 days). Lock contracts and release packages now.`;
  }

  return `${longLeadItems.length} long-lead item(s) identified with manageable float. Maintain active procurement tracking.`;
}

export function buildProcurementScheduleAnalysis(
  estimate: Pick<Estimate, "id" | "projectName" | "createdAt" | "lineItems" | "scheduleStartDate" | "scheduleEndDate" | "actualStartDate" | "actualEndDate">,
  options?: ProcurementScheduleOptions
): ProcurementScheduleAnalysis {
  const referenceDate = normalizeDate(options?.referenceDate ?? new Date()) ?? new Date();
  const timeline = resolveTimeline(estimate, referenceDate);
  const longLeadThresholdDays = Math.max(1, Math.floor(options?.longLeadThresholdDays ?? DEFAULT_LONG_LEAD_THRESHOLD_DAYS));

  const analyzedItems: ProcurementScheduleImpact[] = [];
  for (const item of normalizeLineItems(estimate.lineItems)) {
    const rule = findRule(item);
    if (!rule) continue;

    analyzedItems.push(toImpact(item, rule, timeline, referenceDate, longLeadThresholdDays));
  }

  analyzedItems.sort((a, b) => {
    const severityDelta = severityRank(a.scheduleCriticality) - severityRank(b.scheduleCriticality);
    if (severityDelta !== 0) return severityDelta;
    if (a.floatDays !== b.floatDays) return a.floatDays - b.floatDays;
    return a.description.localeCompare(b.description);
  });

  const longLeadItems = analyzedItems.filter((item) => item.isLongLead);
  const criticalCount = longLeadItems.filter((item) => item.scheduleCriticality === "critical").length;
  const highCount = longLeadItems.filter((item) => item.scheduleCriticality === "high").length;

  const recommendedActions = new Set<string>();
  if (criticalCount > 0) {
    recommendedActions.add("Issue early-release POs for critical long-lead items immediately.");
    recommendedActions.add("Escalate schedule risk to PM/owner and prepare documented change-order exposure.");
  }
  if (highCount > 0) {
    recommendedActions.add("Finalize procurement contracts for high-risk items before float reaches zero.");
  }
  if (longLeadItems.length > 0) {
    recommendedActions.add("Track long-lead items in weekly procurement coordination with submittal status and release gates.");
  }

  const assumptions = [
    ...timeline.assumptions,
    `Long-lead classification threshold set to ${longLeadThresholdDays} combined fabrication+shipping days.`,
    "Durations are rule-based defaults; replace with vendor quotations when available.",
  ];

  return {
    generatedAt: new Date().toISOString(),
    referenceDate: formatDate(referenceDate),
    projectTimeline: {
      startDate: formatDate(timeline.projectStart),
      endDate: formatDate(timeline.projectEnd),
      durationDays: timeline.durationDays,
      assumedStartDate: timeline.assumedStartDate,
      assumedEndDate: timeline.assumedEndDate,
    },
    thresholds: {
      longLeadThresholdDays,
      defaultProjectDurationDays: DEFAULT_PROJECT_DURATION_DAYS,
    },
    analyzedItems,
    longLeadItems,
    impactSummary: topLevelSummary(longLeadItems),
    recommendedActions: [...recommendedActions],
    assumptions,
  };
}

export function attachProcurementScheduleAnalysis<
  T extends Pick<
    Estimate,
    "id" | "projectName" | "createdAt" | "lineItems" | "scheduleStartDate" | "scheduleEndDate" | "actualStartDate" | "actualEndDate"
  >
>(
  estimate: T,
  options?: ProcurementScheduleOptions
): T & { lineItems: LineItem[]; procurementScheduleAnalysis: ProcurementScheduleAnalysis } {
  const analysis = buildProcurementScheduleAnalysis(estimate, options);
  const impactById = new Map(analysis.analyzedItems.map((impact) => [impact.lineItemId, impact]));

  const nextLineItems = normalizeLineItems(estimate.lineItems).map((item) => {
    const impact = impactById.get(item.id);
    if (!impact) {
      return item;
    }

    return {
      ...item,
      procurementClass: impact.procurementClass,
      isLongLead: impact.isLongLead,
      procurementScheduleImpact: impact,
    };
  });

  return {
    ...estimate,
    lineItems: nextLineItems,
    procurementScheduleAnalysis: analysis,
  };
}
