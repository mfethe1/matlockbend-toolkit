import type { LineItem } from "@/types/estimate";

export type QAFindingSeverity = "info" | "warning" | "critical";

export interface QAFinding {
  code: string;
  severity: QAFindingSeverity;
  message: string;
  details?: Record<string, unknown>;
}

export interface QAGateInput {
  estimate?: {
    lineItems?: Array<Partial<LineItem>>;
  };
  model?: unknown;
}

export interface QAGateResult {
  score: number;
  pass: boolean;
  findings: QAFinding[];
  summary: string;
}

interface ModelBounds {
  width: number;
  depth: number;
  height: number;
}

const MAX_REALISTIC_DIMENSION_FT = 10_000;
const MIN_REALISTIC_DIMENSION_FT = 0.05;

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function estimateTradeKey(text: string): string {
  const t = text.toLowerCase();
  if (/pipe|plumb|sewer|drain|water/.test(t)) return "plumbing";
  if (/conduit|electrical|wire|panel|lighting/.test(t)) return "electrical";
  if (/slab|concrete|foundation|footing|rebar|masonry/.test(t)) return "concrete";
  if (/wall|frame|stud|beam|column|joist/.test(t)) return "framing";
  if (/hvac|duct|air\s*handler|furnace/.test(t)) return "hvac";
  if (/earth|excavat|grading|trench|site/.test(t)) return "site";
  return "general";
}

function modelTradeKey(text: string): string {
  return estimateTradeKey(text);
}

function getModelBounds(model: any): ModelBounds | null {
  if (!model || typeof model !== "object") return null;

  if (model.bounds) {
    const minX = toNumber(model.bounds.minX);
    const maxX = toNumber(model.bounds.maxX);
    const minZ = toNumber(model.bounds.minZ);
    const maxZ = toNumber(model.bounds.maxZ);

    if (minX !== null && maxX !== null && minZ !== null && maxZ !== null) {
      const width = Math.abs(maxX - minX);
      const depth = Math.abs(maxZ - minZ);
      const roomHeights = Array.isArray(model.rooms)
        ? model.rooms.map((r: any) => toNumber(r?.height) ?? 0)
        : [];
      const pipeElevations = Array.isArray(model.pipes)
        ? model.pipes.map((p: any) => Math.abs(toNumber(p?.start?.[1]) ?? 0) + Math.abs(toNumber(p?.end?.[1]) ?? 0))
        : [];
      const inferredHeight = Math.max(0, ...roomHeights, ...pipeElevations, 1);
      return { width, depth, height: inferredHeight };
    }
  }

  if (model.scene) {
    const width = toNumber(model.scene.width_ft);
    const depth = toNumber(model.scene.depth_ft);
    if (width !== null && depth !== null) {
      const objectHeights = Array.isArray(model.objects)
        ? model.objects.map((o: any) => toNumber(o?.geometry?.dimensions?.height) ?? 0)
        : [];
      return {
        width,
        depth,
        height: Math.max(1, ...objectHeights),
      };
    }
  }

  if (model.primitive?.dimensions) {
    const d = model.primitive.dimensions;
    const length = toNumber(d.length) ?? 0;
    const width = toNumber(d.width) ?? 0;
    const height = toNumber(d.height) ?? toNumber(d.diameter) ?? 0;
    return { width: length, depth: width, height };
  }

  return null;
}

function collectModelPrimitives(model: any): any[] {
  if (!model || typeof model !== "object") return [];

  if (Array.isArray(model.objects)) return model.objects;

  if (Array.isArray(model.primitives)) return model.primitives;

  if (model.primitive) return [model.primitive];

  const fromRooms = Array.isArray(model.rooms) ? model.rooms : [];
  const fromPipes = Array.isArray(model.pipes) ? model.pipes : [];

  if (fromRooms.length || fromPipes.length) return [...fromRooms, ...fromPipes];

  return [];
}

function getTradeMarkers(model: any): string[] {
  if (!model || typeof model !== "object") return [];

  const candidate = model.tradeLayers ?? model.tradeLayerMarkers ?? model.layersByTrade;
  if (!candidate) return [];

  if (Array.isArray(candidate)) {
    return candidate
      .map((entry) => {
        if (typeof entry === "string") return entry;
        if (entry && typeof entry === "object") {
          return String((entry as Record<string, unknown>).trade ?? (entry as Record<string, unknown>).name ?? "");
        }
        return "";
      })
      .filter(Boolean)
      .map((s) => s.toLowerCase());
  }

  if (typeof candidate === "object") {
    return Object.keys(candidate).map((k) => k.toLowerCase());
  }

  return [];
}

function scoreFromFindings(findings: QAFinding[]): number {
  let score = 100;

  for (const finding of findings) {
    if (finding.severity === "critical") score -= 30;
    if (finding.severity === "warning") score -= 12;
    if (finding.severity === "info") score -= 2;
  }

  return Math.max(0, Math.min(100, score));
}

export function validate3DModelConsistency(input: QAGateInput): QAGateResult {
  const findings: QAFinding[] = [];
  const lineItems = input.estimate?.lineItems ?? [];
  const model = input.model ?? {};

  // 1) Dimensional sanity checks
  const bounds = getModelBounds(model);
  if (!bounds) {
    findings.push({
      code: "BOUNDS_MISSING",
      severity: "warning",
      message: "Model bounds could not be determined.",
    });
  } else {
    const dims: Array<[keyof ModelBounds, number]> = [
      ["width", bounds.width],
      ["depth", bounds.depth],
      ["height", bounds.height],
    ];

    for (const [name, value] of dims) {
      if (!Number.isFinite(value) || value <= 0) {
        findings.push({
          code: "DIMENSION_INVALID",
          severity: "critical",
          message: `Invalid ${name} dimension (${String(value)}).`,
          details: { dimension: name, value },
        });
      } else if (value < MIN_REALISTIC_DIMENSION_FT) {
        findings.push({
          code: "DIMENSION_TOO_SMALL",
          severity: "warning",
          message: `${name} dimension is unrealistically small (${value.toFixed(3)} ft).`,
          details: { dimension: name, value, min: MIN_REALISTIC_DIMENSION_FT },
        });
      } else if (value > MAX_REALISTIC_DIMENSION_FT) {
        findings.push({
          code: "DIMENSION_TOO_LARGE",
          severity: "warning",
          message: `${name} dimension is unrealistically large (${value.toFixed(2)} ft).`,
          details: { dimension: name, value, max: MAX_REALISTIC_DIMENSION_FT },
        });
      }
    }
  }

  // 2) Quantity coherence checks
  const primitives = collectModelPrimitives(model);
  const scopedLineItems = lineItems.filter((item) => (toNumber(item.quantity) ?? 0) > 0 && !item.nicExcluded);

  if (scopedLineItems.length > 0) {
    const coverage = primitives.length / scopedLineItems.length;

    if (primitives.length === 0) {
      findings.push({
        code: "NO_PRIMITIVES",
        severity: "critical",
        message: "No model primitives generated for non-empty estimate quantities.",
        details: { expectedLineItems: scopedLineItems.length },
      });
    } else if (coverage < 0.5) {
      findings.push({
        code: "LOW_PRIMITIVE_COVERAGE",
        severity: "warning",
        message: "Primitive count is low relative to estimate line items.",
        details: {
          primitiveCount: primitives.length,
          estimateCount: scopedLineItems.length,
          coverage: Number(coverage.toFixed(2)),
        },
      });
    }

    const comparablePrimitives = primitives.filter((p) => toNumber(p?.data?.quantity ?? p?.quantity) !== null);
    if (comparablePrimitives.length > 0) {
      const estimateQuantity = scopedLineItems.reduce((sum, item) => sum + (toNumber(item.quantity) ?? 0), 0);
      const modelQuantity = comparablePrimitives.reduce(
        (sum, p) => sum + (toNumber(p?.data?.quantity ?? p?.quantity) ?? 0),
        0
      );
      const normalizedDiff = estimateQuantity > 0
        ? Math.abs(modelQuantity - estimateQuantity) / estimateQuantity
        : 0;

      if (normalizedDiff > 0.5) {
        findings.push({
          code: "QUANTITY_MISMATCH",
          severity: "warning",
          message: "Model quantity totals diverge from estimate quantities.",
          details: {
            estimateQuantity,
            modelQuantity,
            normalizedDiff: Number(normalizedDiff.toFixed(2)),
          },
        });
      }
    }

    const expectedTrades = new Set(
      scopedLineItems.map((item) => estimateTradeKey(`${item.category ?? ""} ${item.description ?? ""}`))
    );

    const representedTrades = new Set(
      primitives.map((primitive) =>
        modelTradeKey(
          `${primitive?.type ?? ""} ${primitive?.label ?? ""} ${primitive?.description ?? ""} ${primitive?.data?.description ?? ""}`
        )
      )
    );

    const missingTradeRepresentations = Array.from(expectedTrades).filter((trade) => !representedTrades.has(trade));
    if (missingTradeRepresentations.length > 0) {
      findings.push({
        code: "MISSING_TRADE_REPRESENTATION",
        severity: "warning",
        message: "Some estimate trades are not represented by generated primitives.",
        details: { missingTrades: missingTradeRepresentations },
      });
    }
  }

  // 3) Trade layer marker checks (when marker metadata exists)
  const tradeMarkers = getTradeMarkers(model);
  if (tradeMarkers.length > 0 && lineItems.length > 0) {
    const expectedTrades = Array.from(
      new Set(lineItems.map((item) => estimateTradeKey(`${item.category ?? ""} ${item.description ?? ""}`)))
    ).filter((trade) => trade !== "general");

    const missingMarkers = expectedTrades.filter((trade) => !tradeMarkers.includes(trade));

    if (missingMarkers.length > 0) {
      findings.push({
        code: "MISSING_TRADE_MARKERS",
        severity: "warning",
        message: "Trade-layer markers are present but incomplete.",
        details: { missingTrades: missingMarkers, availableMarkers: tradeMarkers },
      });
    }
  }

  const score = scoreFromFindings(findings);
  const criticalCount = findings.filter((f) => f.severity === "critical").length;
  const pass = score >= 70 && criticalCount === 0;

  return {
    score,
    pass,
    findings,
    summary: pass
      ? `3D QA gate passed (${score}/100).`
      : `3D QA gate failed (${score}/100). Resolve critical or high-impact consistency findings.`,
  };
}
