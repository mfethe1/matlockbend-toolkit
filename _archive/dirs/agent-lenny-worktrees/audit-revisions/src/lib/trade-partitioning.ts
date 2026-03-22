/**
 * Trade Partitioning Engine
 *
 * Breaks a monolithic estimate into CSI MasterFormat trade bid packages.
 * Each package can be sent to the relevant subcontractor for pricing.
 *
 * This is how real GCs work: they don't send one PDF to everyone.
 * They break plans into trade packages and solicit bids per division.
 */

import type { LineItem } from "@/types/estimate";

// ─── CSI MasterFormat Division Mapping ──────────────────────────────

export interface TradePackage {
  divisionCode: string;     // "03", "23", "31", etc.
  divisionName: string;     // "Concrete", "HVAC", "Earthwork"
  tradeLabel: string;       // "Concrete Contractor", "HVAC Subcontractor"
  icon: string;
  color: string;
  lineItems: LineItem[];
  subtotal: number;
  itemCount: number;
  /** Common subcontractor specialties for this division */
  typicalSubs: string[];
}

export interface TradePartitionResult {
  packages: TradePackage[];
  unclassified: LineItem[];  // Items that couldn't be classified
  totalValue: number;
  packageCount: number;
  /** Suggested GC self-perform packages (typically < $20K or GC overhead) */
  selfPerformPackages: string[];
}

// ─── CSI Division Definitions ───────────────────────────────────────

interface CSIDivision {
  code: string;
  name: string;
  tradeLabel: string;
  icon: string;
  color: string;
  keywords: RegExp[];
  typicalSubs: string[];
}

const CSI_DIVISIONS: CSIDivision[] = [
  {
    code: "01",
    name: "General Requirements",
    tradeLabel: "General Contractor",
    icon: "📋",
    color: "#6366f1",
    keywords: [
      /\bgeneral\s*(conditions|requirements)\b/i, /\bmobilization\b/i,
      /\bbonds?\b/i, /\binsurance\b/i, /\bpermit\b/i, /\bproject\s*management\b/i,
      /\btemporary\s*(facilities|power|fence)\b/i, /\bcleanup\b/i,
      /\bfinal\s*clean/i, /\bdumpster\b/i, /\bwaste\s*removal\b/i,
      /\bsuperintendent\b/i, /\boverhead\b/i, /\bprofit\b/i,
      /\brisk\b/i, /\bcontingency\b/i,
    ],
    typicalSubs: ["Self-perform"],
  },
  {
    code: "02",
    name: "Existing Conditions",
    tradeLabel: "Demolition Contractor",
    icon: "🔨",
    color: "#ef4444",
    keywords: [
      /\bdemolition\b/i, /\babatement\b/i, /\basbestos\b/i,
      /\blead\s*paint\b/i, /\bsite\s*clearing\b/i, /\btree\s*removal\b/i,
      /\bexisting\b.*remov/i, /\bsalvage\b/i,
    ],
    typicalSubs: ["Demolition contractor", "Environmental abatement"],
  },
  {
    code: "03",
    name: "Concrete",
    tradeLabel: "Concrete Contractor",
    icon: "🧱",
    color: "#78716c",
    keywords: [
      /\bconcrete\b/i, /\bfoundation\b/i, /\bfooting\b/i, /\bslab\b/i,
      /\breinforc/i, /\brebar\b/i, /\bformwork\b/i, /\bfinish\s*grade\b/i,
      /\bcurb\b/i, /\bgutter\b/i, /\bsidewalk\b/i, /\bcmu\b/i,
      /\bmasonry\b/i, /\bbrick\b/i, /\bblock\b/i,
    ],
    typicalSubs: ["Flatwork contractor", "Foundation contractor", "Mason"],
  },
  {
    code: "05",
    name: "Metals",
    tradeLabel: "Steel Contractor",
    icon: "🏗️",
    color: "#64748b",
    keywords: [
      /\bstructural\s*steel\b/i, /\bsteel\s*beam\b/i, /\bbar\s*joist\b/i,
      /\bmetal\s*deck\b/i, /\brailing\b/i, /\bstair\b.*metal/i,
      /\biron\s*work\b/i, /\bwelding\b/i,
    ],
    typicalSubs: ["Steel fabricator", "Ironworker"],
  },
  {
    code: "06",
    name: "Wood, Plastics & Composites",
    tradeLabel: "Framing Contractor",
    icon: "🪵",
    color: "#92400e",
    keywords: [
      /\bframing\b/i, /\blumber\b/i, /\bwood\b/i, /\btruss\b/i,
      /\brafter\b/i, /\bsheathing\b/i, /\bplywood\b/i,
      /\bcarpentry\b/i, /\btrim\b/i, /\bmolding\b/i,
      /\bcabinet\b/i, /\bcountertop\b/i, /\bmillwork\b/i,
    ],
    typicalSubs: ["Framing sub", "Finish carpenter", "Cabinet shop"],
  },
  {
    code: "07",
    name: "Thermal & Moisture Protection",
    tradeLabel: "Roofing / Insulation Contractor",
    icon: "🏠",
    color: "#a16207",
    keywords: [
      /\broofing\b/i, /\bshingle\b/i, /\bmembrane\b/i,
      /\binsulation\b/i, /\bwaterproofing\b/i, /\bflashing\b/i,
      /\bsealant\b/i, /\bcaulk\b/i, /\bvapor\s*barrier\b/i,
      /\bsiding\b/i, /\bexterior\s*finish\b/i,
    ],
    typicalSubs: ["Roofer", "Insulation sub", "Waterproofing"],
  },
  {
    code: "08",
    name: "Openings",
    tradeLabel: "Door & Window Supplier",
    icon: "🚪",
    color: "#7c3aed",
    keywords: [
      /\bdoor\b/i, /\bwindow\b/i, /\bglass\b/i, /\bglazing\b/i,
      /\bhardware\b/i, /\boverhead\s*door\b/i, /\bgarage\s*door\b/i,
      /\bstorefron/i, /\bcurtain\s*wall\b/i,
    ],
    typicalSubs: ["Door supplier", "Window installer", "Glazier"],
  },
  {
    code: "09",
    name: "Finishes",
    tradeLabel: "Finishes Contractor",
    icon: "🎨",
    color: "#c084fc",
    keywords: [
      /\bdrywall\b/i, /\bgypsum\b/i, /\bpainting\b/i, /\bpaint\b/i,
      /\bflooring\b/i, /\btile\b/i, /\bcarpet\b/i, /\bhardwood\b/i,
      /\bvinyl\b/i, /\bacoustical\b/i, /\bceiling\b/i, /\bplaster\b/i,
      /\bwallpaper\b/i, /\bepoxy\b/i, /\bstain\b/i,
    ],
    typicalSubs: ["Drywall sub", "Painter", "Flooring installer", "Tile setter"],
  },
  {
    code: "22",
    name: "Plumbing",
    tradeLabel: "Plumbing Contractor",
    icon: "🔧",
    color: "#3b82f6",
    keywords: [
      /\bplumbing\b/i, /\bpipe\b.*water/i, /\bfixture\b/i,
      /\btoilet\b/i, /\bsink\b/i, /\bfaucet\b/i, /\bwater\s*heater\b/i,
      /\bdrain\b.*interior/i, /\bbackflow\b/i, /\bwater\s*service\b/i,
      /\bshower\b/i, /\bbathtub\b/i,
    ],
    typicalSubs: ["Licensed plumber"],
  },
  {
    code: "23",
    name: "HVAC",
    tradeLabel: "HVAC Contractor",
    icon: "❄️",
    color: "#06b6d4",
    keywords: [
      /\bhvac\b/i, /\bfurnace\b/i, /\bair\s*condition/i, /\bac\s*unit\b/i,
      /\bductwork\b/i, /\bair\s*handler\b/i, /\bthermostat\b/i,
      /\bheat\s*pump\b/i, /\bventilation\b/i, /\bexhaust\s*fan\b/i,
      /\brefrigeration\b/i, /\bRTU\b/i, /\brooftop\s*unit\b/i,
    ],
    typicalSubs: ["Licensed HVAC contractor"],
  },
  {
    code: "26",
    name: "Electrical",
    tradeLabel: "Electrical Contractor",
    icon: "⚡",
    color: "#eab308",
    keywords: [
      /\belectrical\b/i, /\bwiring\b/i, /\bpanel\b/i, /\bbreaker\b/i,
      /\bswitch\b/i, /\boutlet\b/i, /\breceptacle\b/i, /\blighting\b/i,
      /\blight\s*fixture\b/i, /\bconduit\b/i, /\btransformer\b/i,
      /\bgenerator\b/i, /\bfire\s*alarm\b/i,
    ],
    typicalSubs: ["Licensed electrician"],
  },
  {
    code: "31",
    name: "Earthwork",
    tradeLabel: "Grading Contractor",
    icon: "⛏️",
    color: "#854d0e",
    keywords: [
      /\bearthwork\b/i, /\bgrading\b/i, /\bexcavat/i, /\bfill\b/i,
      /\bbackfill\b/i, /\bcompact/i, /\bsubgrade\b/i,
      /\btopsoil\b/i, /\brock\s*excavat/i, /\bdewater/i,
      /\bcut\b.*fill/i, /\btrench/i, /\bboring\b/i,
      /\bjack\s*[&and]*\s*bore/i, /\bdirectional\s*drill/i,
    ],
    typicalSubs: ["Excavation sub", "Grading contractor"],
  },
  {
    code: "32",
    name: "Exterior Improvements",
    tradeLabel: "Paving / Landscape Contractor",
    icon: "🌳",
    color: "#16a34a",
    keywords: [
      /\bpaving\b/i, /\basphalt\b/i, /\blandscap/i, /\bsod\b/i,
      /\birrigation\b/i, /\bfence\b/i, /\bfencing\b/i,
      /\bseeding\b/i, /\bmulch\b/i, /\bretaining\s*wall\b/i,
      /\bsignage\b/i, /\bstriping\b/i, /\bparking\s*lot\b/i,
      /\baggregate\s*base\b/i, /\bbase\s*course\b/i,
    ],
    typicalSubs: ["Paving contractor", "Landscaper", "Fence installer"],
  },
  {
    code: "33",
    name: "Utilities",
    tradeLabel: "Utility Contractor",
    icon: "🔧",
    color: "#0ea5e9",
    keywords: [
      /\bsewer\b/i, /\bsanitary\b/i, /\bstorm\s*drain\b/i,
      /\bwater\s*main\b/i, /\bfire\s*hydrant\b/i, /\bmanhole\b/i,
      /\bvalve\s*box\b/i, /\bgate\s*valve\b/i, /\bservice\s*connect/i,
      /\bPVC\b.*pipe/i, /\bRCP\b/i, /\bDIP\b/i,
      /\bSDR/i, /\bconduit\b.*underground/i,
      /\bcatch\s*basin\b/i, /\binlet\b/i,
      /\bbedding\b/i, /\bstone\b.*pipe/i,
    ],
    typicalSubs: ["Underground utility contractor", "Pipe layer"],
  },
  {
    code: "40",
    name: "Erosion Control & Environmental",
    tradeLabel: "Environmental Contractor",
    icon: "🌊",
    color: "#22d3ee",
    keywords: [
      /\berosion\s*control\b/i, /\bsilt\s*fence\b/i, /\bwattle\b/i,
      /\bSWPPP\b/i, /\bNPDES\b/i, /\bsediment/i,
      /\bstabiliz/i, /\bhydroseed/i, /\briprap\b/i,
      /\bstormwater\s*management\b/i, /\bdetention\b/i, /\bretention\b/i,
    ],
    typicalSubs: ["Erosion control sub", "Environmental contractor"],
  },
  {
    code: "34",
    name: "Transportation",
    tradeLabel: "Traffic Control",
    icon: "🚧",
    color: "#f97316",
    keywords: [
      /\btraffic\s*control\b/i, /\bmaintenance\s*of\s*traffic\b/i, /\bMOT\b/,
      /\bsignal\b/i, /\bguard\s*rail\b/i, /\bbarrier\b/i,
      /\bpavement\s*marking\b/i, /\bsign\b.*traffic/i,
    ],
    typicalSubs: ["Traffic control company"],
  },
  {
    code: "44",
    name: "Testing & Inspection",
    tradeLabel: "Testing Lab",
    icon: "🔬",
    color: "#8b5cf6",
    keywords: [
      /\btesting\b/i, /\binspect/i, /\bCCTV\b/i, /\bmandrel\b/i,
      /\bair\s*test\b/i, /\bpressure\s*test\b/i, /\bcompaction\s*test\b/i,
      /\bsurvey\b/i, /\bstaking\b/i, /\bas.built\b/i,
    ],
    typicalSubs: ["Geotechnical lab", "Third-party inspector"],
  },
];

// ─── Core Partitioning Logic ────────────────────────────────────────

/**
 * Classify a single line item into its CSI division.
 */
function classifyLineItem(item: LineItem): string | null {
  const searchText = `${item.description} ${item.category} ${item.notes || ""}`.toLowerCase();

  let bestMatch: { code: string; hits: number } | null = null;

  for (const div of CSI_DIVISIONS) {
    const hits = div.keywords.filter((kw) => kw.test(searchText)).length;
    if (hits > 0 && (!bestMatch || hits > bestMatch.hits)) {
      bestMatch = { code: div.code, hits };
    }
  }

  return bestMatch?.code ?? null;
}

/**
 * Partition a flat list of line items into CSI trade packages.
 */
export function partitionByTrade(lineItems: LineItem[]): TradePartitionResult {
  const packageMap = new Map<string, TradePackage>();
  const unclassified: LineItem[] = [];

  // Initialize all possible packages
  for (const div of CSI_DIVISIONS) {
    packageMap.set(div.code, {
      divisionCode: div.code,
      divisionName: div.name,
      tradeLabel: div.tradeLabel,
      icon: div.icon,
      color: div.color,
      lineItems: [],
      subtotal: 0,
      itemCount: 0,
      typicalSubs: div.typicalSubs,
    });
  }

  // Classify each line item
  for (const item of lineItems) {
    const divCode = classifyLineItem(item);
    if (divCode && packageMap.has(divCode)) {
      const pkg = packageMap.get(divCode)!;
      pkg.lineItems.push(item);
      pkg.subtotal += item.totalCost;
      pkg.itemCount++;
    } else {
      unclassified.push(item);
    }
  }

  // Filter out empty packages
  const packages = Array.from(packageMap.values())
    .filter((p) => p.itemCount > 0)
    .sort((a, b) => b.subtotal - a.subtotal);

  const totalValue = packages.reduce((s, p) => s + p.subtotal, 0);

  // Identify self-perform packages (small scope the GC would do themselves)
  const selfPerformPackages = packages
    .filter((p) => p.subtotal < 20000 || p.divisionCode === "01")
    .map((p) => p.divisionCode);

  return {
    packages,
    unclassified,
    totalValue,
    packageCount: packages.length,
    selfPerformPackages,
  };
}

/**
 * Get the CSI division info for display purposes.
 */
export function getDivisionInfo(code: string): CSIDivision | undefined {
  return CSI_DIVISIONS.find((d) => d.code === code);
}

/**
 * Get all known CSI divisions.
 */
export function getAllDivisions(): CSIDivision[] {
  return CSI_DIVISIONS;
}
