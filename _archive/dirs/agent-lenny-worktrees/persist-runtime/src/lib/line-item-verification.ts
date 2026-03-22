import type { LineItem, Room } from "@/types/estimate";

type Severity = "info" | "warning" | "blocker";

export interface ValidationFinding {
  code: string;
  severity: Severity;
  message: string;
}

export interface LineItemValidation {
  itemId: string;
  score: number; // 0-100 feasibility confidence
  risk: "low" | "medium" | "high";
  findings: ValidationFinding[];
  context: {
    matchedRooms: string[];
    matchedZones: string[];
    inferredPurpose: string[];
  };
}

interface ValidationInput {
  lineItems: LineItem[];
  rooms?: Room[];
}

const ROOM_CONTEXT = [
  "bedroom",
  "bath",
  "bathroom",
  "kitchen",
  "living",
  "dining",
  "family",
  "master",
  "garage",
  "mudroom",
  "hall",
  "closet",
  "porch",
  "patio",
  "deck",
  "laundry",
  "office",
];

const ENV_CONTEXT = [
  "site",
  "yard",
  "lot",
  "pond",
  "ponds",
  "water",
  "drive",
  "driveway",
  "swale",
  "easement",
  "storm",
  "drain",
  "sump",
  "sewer",
  "manhole",
  "utility",
  "grading",
  "excav",
  "foundation",
  "footing",
  "slab",
  "retaining",
];

const INTERIOR_TASKS = [
  "drywall",
  "wall",
  "paint",
  "trim",
  "baseboard",
  "flooring",
  "tile",
  "carpet",
  "interior",
  "dry wall",
  "ceiling",
];

const SITE_TASKS = [
  "excavate",
  "grading",
  "sitework",
  "earthwork",
  "erosion",
  "sod",
  "landscape",
  "storm",
  "utility",
  "sewer",
  "water",
  "pond",
  "retaining",
];

function normalizeText(value: string) {
  return (value || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();
}

function includesAny(text: string, tokens: string[]) {
  return tokens.some((token) => text.includes(token));
}

function extractRoomMatches(item: LineItem, rooms: Room[] = []) {
  const haystack = normalizeText(`${item.description} ${item.category}`);
  const matchedRooms: string[] = [];
  const roomZones: string[] = [];

  if (rooms.length > 0) {
    for (const room of rooms) {
      const roomNorm = normalizeText(room.name);
      const words = roomNorm.split(" ");
      const hasWordMatch = words.some((w) => w.length > 2 && haystack.includes(w));
      if (hasWordMatch) {
        matchedRooms.push(room.name);
      }
      if (includesAny(roomNorm, ENV_CONTEXT)) {
        roomZones.push(room.name);
      }
    }
  }

  for (const zone of ENV_CONTEXT) {
    if (haystack.includes(zone)) roomZones.push(zone);
  }

  return {
    matchedRooms: Array.from(new Set(matchedRooms)),
    matchedZones: Array.from(new Set(roomZones)),
  };
}

function inferPurpose(text: string) {
  const purposes: string[] = [];
  if (includesAny(text, INTERIOR_TASKS)) purposes.push("interior-finish");
  if (includesAny(text, SITE_TASKS)) purposes.push("sitework");
  if (includesAny(text, ["framing", "structural", "beam", "joist", "stud", "footing", "foundation", "slab"])) {
    purposes.push("structural");
  }
  if (includesAny(text, ["electrical", "plumbing", "hvac", "heating", "cooling", "fire", "water heater"])) {
    purposes.push("mech");
  }
  return purposes;
}

function checkItem(item: LineItem, context: ReturnType<typeof extractRoomMatches>, roomsKnown: boolean) {
  const text = normalizeText(`${item.description} ${item.category} ${item.unit}`);
  const findings: ValidationFinding[] = [];
  const isPondRelatedZone = context.matchedZones.some((z) => includesAny(z, ["pond", "water", "drain", "swale", "storm", "sewer", "manhole"]));
  const isInterior = context.matchedRooms.some((r) => includesAny(normalizeText(r), ROOM_CONTEXT));
  const hasInteriorTask = includesAny(text, INTERIOR_TASKS);
  const hasSiteTask = includesAny(text, SITE_TASKS);

  if (hasInteriorTask && isPondRelatedZone) {
    findings.push({
      code: "POND-INT-FEASIBILITY",
      severity: "blocker",
      message: "Interior finish task (drywall/paint/flooring) appears in pond/grade/drainage zone. Verify not in or near waterbody footprint.",
    });
  }

  if (hasSiteTask && isInterior) {
    findings.push({
      code: "SITE-IN-HOUSING",
      severity: "warning",
      message: "Sitework/excavation task is linked to interior room-level scope. Confirm this is external grading only.",
    });
  }

  if (includesAny(text, ["drywall", "paint", "tile", "flooring", "ceiling"]) && context.matchedRooms.length === 0 && !context.matchedZones.length) {
    findings.push({
      code: "NO-LOCATION-CONTEXT",
      severity: "warning",
      message: "No room/zone match found for this finish item; verify exact placement before pricing.",
    });
  }

  if (!roomsKnown) {
    findings.push({
      code: "MISSING-PLAN-SCOPE",
      severity: "info",
      message: "No room layout detected in current estimate; use lot/room context before finalizing location-critical items.",
    });
  }

  const highQtyThreshold = item.unit.toLowerCase().includes("sf") || item.unit.toLowerCase().includes("sqft") ? 5000 : 1500;
  if (item.quantity > highQtyThreshold && context.matchedRooms.length > 0) {
    findings.push({
      code: "UNUSUAL-QTY",
      severity: "warning",
      message: `Quantity ${item.quantity} ${item.unit} is unusually high for single room-level assignment. Check if this should be project-level aggregate.`,
    });
  }

  return findings;
}

function computeRisk(findings: ValidationFinding[]) {
  const hasBlocker = findings.some((f) => f.severity === "blocker");
  if (hasBlocker) return { risk: "high" as const, score: 45 };

  const warningCount = findings.filter((f) => f.severity === "warning").length;
  if (warningCount >= 2) return { risk: "high" as const, score: 50 };
  if (warningCount === 1) return { risk: "medium" as const, score: 72 };
  if (findings.length > 0) return { risk: "low" as const, score: 82 };
  return { risk: "low" as const, score: 95 };
}

export function evaluateLineItemPlacement(lineItems: LineItem[], rooms?: Room[]): LineItemValidation[] {
  const roomList = rooms || [];
  const roomsKnown = roomList.length > 0;

  const contextMap = new Map<string, ReturnType<typeof extractRoomMatches> & { inferredPurpose: string[] }>();
  for (const item of lineItems) {
    const roomContext = extractRoomMatches(item, roomList);
    const inferredPurpose = inferPurpose(normalizeText(`${item.description} ${item.category}`));
    contextMap.set(item.id, { ...roomContext, inferredPurpose });
  }

  const validations: LineItemValidation[] = lineItems.map((item) => {
    const context = contextMap.get(item.id) || { matchedRooms: [], matchedZones: [], inferredPurpose: [] };
    const findings = checkItem(item, context, roomsKnown);

    const { risk, score } = computeRisk(findings);
    return {
      itemId: item.id,
      risk,
      score,
      findings,
      context: {
        matchedRooms: context.matchedRooms,
        matchedZones: context.matchedZones,
        inferredPurpose: context.inferredPurpose,
      },
    };
  });

  // Cross-item dependency checks: dry-ness of interior finishes without structural shell in same room
  const byRoom = new Map<string, LineItem[]>();
  for (const item of lineItems) {
    const itemContext = contextMap.get(item.id);
    const room = itemContext?.matchedRooms?.[0] || "__unassigned__";
    if (!byRoom.has(room)) byRoom.set(room, []);
    byRoom.get(room)!.push(item);
  }

  for (const [roomName, items] of byRoom.entries()) {
    const hasFraming = items.some((i) => inferPurpose(normalizeText(`${i.description} ${i.category}`)).includes("structural"));
    const hasInteriorFin = items.some((i) => inferPurpose(normalizeText(`${i.description} ${i.category}`)).includes("interior-finish"));
    const hasFoundation = items.some((i) => normalizeText(i.description + " " + i.category).includes("foundation") || normalizeText(i.description + " " + i.category).includes("footing") || normalizeText(i.description + " " + i.category).includes("slab"));
    if (roomName !== "__unassigned__" && hasInteriorFin && !(hasFraming || hasFoundation)) {
      for (const item of items) {
        if (!inferPurpose(normalizeText(`${item.description} ${item.category}`)).includes("interior-finish")) continue;
        const validation = validations.find((v) => v.itemId === item.id);
        if (validation) {
          validation.findings.push({
            code: "NO-STRUCTURE-PRECURSOR",
            severity: "warning",
            message: `Room ${roomName}: interior finish ${item.description} appears without structural shell/footings/framing in same scope. Add prerequisite check.`,
          });
        }
      }
    }
  }

  for (const v of validations) {
    const { risk, score } = computeRisk(v.findings);
    v.risk = risk;
    v.score = score;
  }

  return validations;
}

export function mergeValidationIntoLineItems(lineItems: LineItem[], validations: LineItemValidation[]): LineItem[] {
  const byId = new Map(validations.map((v) => [v.itemId, v]));

  return lineItems.map((item) => {
    const validation = byId.get(item.id);
    if (!validation) return item;

    const highSeverityFindings = validation.findings.filter((f) => f.severity === "blocker" || f.severity === "warning");
    const reason = validation.findings[0]?.message;

    return {
      ...item,
      needsReview: !!(item.needsReview || highSeverityFindings.length > 0),
      reviewReason: item.reviewReason || reason || item.reviewReason,
      syntheticAudit: item.syntheticAudit || validation.risk === "high",
      notes: highSeverityFindings.length > 0
        ? `${item.notes ? `${item.notes}
` : ""}${highSeverityFindings.map((f) => `${f.code}: ${f.message}`).join("\n")}`
        : item.notes,
      confidence: validation.score ? Math.max(Math.min(item.confidence, validation.score / 100), 0.05) : item.confidence,
    };
  });
}
