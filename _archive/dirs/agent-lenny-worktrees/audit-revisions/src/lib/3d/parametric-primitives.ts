import type { LineItem } from "@/types/estimate";

export type PrimitiveType =
  | "wall"
  | "pipe"
  | "conduit"
  | "foundation"
  | "slab"
  | "beam"
  | "column"
  | "trench"
  | "generic";

export interface PrimitiveDimensions {
  length: number;
  width: number;
  height: number;
  diameter?: number;
  thickness?: number;
  depth?: number;
}

export interface ParametricPrimitiveSpec {
  type: PrimitiveType;
  dimensions: PrimitiveDimensions;
  source: "parametric";
  confidence: number;
  reason: string;
}

const FT_TO_M = 0.3048;
const IN_TO_M = 0.0254;

function parseFeetValue(text: string, fallback: number): number {
  const ft = text.match(/(\d+(?:\.\d+)?)\s*(?:ft|feet|foot|')/i);
  if (ft) return Number(ft[1]) * FT_TO_M;
  const inches = text.match(/(\d+(?:\.\d+)?)\s*(?:in|inch|\")/i);
  if (inches) return Number(inches[1]) * IN_TO_M;
  return fallback;
}

function parseDimensionTriplet(text: string): [number, number, number] | null {
  const match = text.match(/(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)/i);
  if (!match) return null;
  return [Number(match[1]) * FT_TO_M, Number(match[2]) * FT_TO_M, Number(match[3]) * FT_TO_M];
}

function parseLineDiameter(text: string): number | undefined {
  const quoted = text.match(/(\d+(?:\.\d+)?)\s*(?:"|in|inch)/i);
  if (quoted) return Number(quoted[1]) * IN_TO_M;
  const nominal = text.match(/(?:\b|^)(\d+(?:\.\d+)?)\s*(?:dia|diameter)\b/i);
  if (nominal) return Number(nominal[1]) * IN_TO_M;
  return undefined;
}

function inferLengthFromQuantity(item: LineItem): number {
  const unit = item.unit.toLowerCase();
  if (unit.includes("lf") || unit.includes("linear") || unit === "ft") {
    return Math.max(item.quantity * FT_TO_M, 0.25);
  }
  return 2.4;
}

function inferAreaLengthWidth(item: LineItem): { length: number; width: number } {
  const unit = item.unit.toLowerCase();
  if (unit.includes("sf") || unit.includes("sqft") || unit.includes("square")) {
    const areaM2 = item.quantity * 0.092903;
    const side = Math.sqrt(Math.max(areaM2, 0.1));
    return { length: side, width: side };
  }
  return { length: 2.4, width: 2.4 };
}

export function mapLineItemToParametricPrimitive(item: LineItem): ParametricPrimitiveSpec | null {
  const haystack = `${item.category} ${item.description}`.toLowerCase();
  const triple = parseDimensionTriplet(item.description);

  if (/\bwall|cmu|masonry\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const height = triple?.[1] ?? parseFeetValue(item.description, 2.74);
    const thickness = parseFeetValue(item.description, 0.15);
    return {
      type: "wall",
      dimensions: { length, width: thickness, height, thickness },
      source: "parametric",
      confidence: 0.95,
      reason: "matched wall keywords",
    };
  }

  if (/\bpipe|sewer|drain|water main|storm\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const diameter = parseLineDiameter(item.description) ?? 0.1524;
    return {
      type: "pipe",
      dimensions: { length, width: diameter, height: diameter, diameter },
      source: "parametric",
      confidence: 0.95,
      reason: "matched pipe keywords",
    };
  }

  if (/\bconduit|emt|pvc conduit|rigid conduit\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const diameter = parseLineDiameter(item.description) ?? 0.03175;
    return {
      type: "conduit",
      dimensions: { length, width: diameter, height: diameter, diameter },
      source: "parametric",
      confidence: 0.92,
      reason: "matched conduit keywords",
    };
  }

  if (/\bfoundation|footing\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const width = triple?.[1] ?? 0.61;
    const height = triple?.[2] ?? 0.61;
    return {
      type: "foundation",
      dimensions: { length, width, height },
      source: "parametric",
      confidence: 0.94,
      reason: "matched foundation keywords",
    };
  }

  if (/\bslab\b/.test(haystack)) {
    const area = inferAreaLengthWidth(item);
    const thickness = parseFeetValue(item.description, 0.1016);
    return {
      type: "slab",
      dimensions: { length: area.length, width: area.width, height: thickness, thickness },
      source: "parametric",
      confidence: 0.95,
      reason: "matched slab keywords",
    };
  }

  if (/\bbeam|girder|joist\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const width = triple?.[1] ?? 0.2;
    const height = triple?.[2] ?? 0.35;
    return {
      type: "beam",
      dimensions: { length, width, height },
      source: "parametric",
      confidence: 0.9,
      reason: "matched beam keywords",
    };
  }

  if (/\bcolumn|post|pier\b/.test(haystack)) {
    const diameter = parseLineDiameter(item.description);
    const height = triple?.[2] ?? parseFeetValue(item.description, 2.74);
    if (diameter) {
      return {
        type: "column",
        dimensions: { length: diameter, width: diameter, height, diameter },
        source: "parametric",
        confidence: 0.92,
        reason: "matched round column keywords",
      };
    }
    return {
      type: "column",
      dimensions: { length: 0.3048, width: 0.3048, height },
      source: "parametric",
      confidence: 0.9,
      reason: "matched column keywords",
    };
  }

  if (/\btrench|excavat\w*|ditch\b/.test(haystack)) {
    const length = triple?.[0] ?? inferLengthFromQuantity(item);
    const width = triple?.[1] ?? parseFeetValue(item.description, 0.61);
    const depth = triple?.[2] ?? parseFeetValue(item.description, 1.22);
    return {
      type: "trench",
      dimensions: { length, width, height: depth, depth },
      source: "parametric",
      confidence: 0.9,
      reason: "matched trench keywords",
    };
  }

  return null;
}
