/**
 * NIC Scanner — "Not In Contract" Assassin
 *
 * A dedicated LLM sub-agent whose ONLY job is to hunt for exclusionary language.
 *
 * Scans blueprint notes, spec pages, and extracted text for:
 *   - NIC / Not In Contract
 *   - By Others / Furnished by Others
 *   - Future Phase / Phase 2
 *   - GC to Provide / Owner to Provide / OFCI
 *   - Allow / Allowance (contractor may over-bid on allowance items)
 *
 * When found:
 *   - Returns structured NICExclusion list
 *   - Flags any LineItem spatially or semantically associated with the note
 *   - Zeros out cost for those items (prevents over-bidding)
 *   - Marks items with nicExcluded=true for red-flag display
 */

import type { LineItem, NICExclusion } from "@/types/estimate";
import type { ExtractionResult } from "./extraction";

// ─── NIC Patterns ─────────────────────────────────────────────────────────────

export const NIC_PATTERNS = [
  /\bNIC\b/i,
  /not\s+in\s+contract/i,
  /by\s+others/i,
  /furnished\s+by\s+others/i,
  /\bFBO\b/i, // Furnished By Others
  /owner\s+furnished/i,
  /owner\s+provided/i,
  /\bOFCI\b/i, // Owner Furnished / Contractor Installed
  /\bOFOI\b/i, // Owner Furnished / Owner Installed
  /gc\s+to\s+provide/i,
  /general\s+contractor\s+to\s+provide/i,
  /future\s+phase/i,
  /phase\s+[2-9ii]/i,
  /by\s+owner/i,
  /\bVIF\b/i, // Verify In Field (often precursor to scope dispute)
  /see\s+separate\s+contract/i,
  /not\s+part\s+of\s+this\s+contract/i,
  /allowance\s+item/i,
];

/**
 * Fast rule-based scan (no LLM needed).
 * Checks raw text strings for NIC patterns and returns any matches.
 */
export function scanTextForNIC(texts: string[]): Array<{ text: string; matchedPattern: string }> {
  const results: Array<{ text: string; matchedPattern: string }> = [];

  for (const text of texts) {
    for (const pattern of NIC_PATTERNS) {
      if (pattern.test(text)) {
        results.push({ text, matchedPattern: pattern.source });
        break; // One match per text is enough
      }
    }
  }

  return results;
}

// ─── LLM-Powered NIC Detection ───────────────────────────────────────────────

const NIC_SCAN_PROMPT = `You are a construction risk analyst specializing in scope exclusions and contract disputes.

Your ONLY job is to scan the provided blueprint notes, spec text, and annotations for exclusionary language that would remove scope from this contractor's contract.

Look specifically for:
- "NIC" or "Not In Contract"
- "By Others" or "Furnished By Others" (FBO)
- "Owner Furnished / Contractor Installed" (OFCI)
- "GC to Provide" or "Owner to Provide"
- "Future Phase" or "Phase 2/3..."
- "By Owner" or "Owner Scope"
- "See Separate Contract"
- Any note spatially near a measured item suggesting it's excluded

For each exclusion found, return:
{
  "nic_exclusions": [
    {
      "item": "Description of what is excluded (e.g., 'Exterior sidewalk along east elevation')",
      "note": "Verbatim text from the document (e.g., 'Sidewalk by others — see GC scope')",
      "page": "Drawing/spec reference if identifiable (e.g., 'Sheet C-4, Note 12')",
      "related_keywords": ["sidewalk", "walk", "concrete walk"]
    }
  ]
}

If NO exclusionary language is found, return: {"nic_exclusions": []}

Do NOT flag normal construction scope. Only flag explicit exclusions.`;

export interface NICDetectionResult {
  exclusions: NICExclusion[];
  rawMatches: Array<{ text: string; matchedPattern: string }>;
  llmUsed: boolean;
}

/**
 * Scan extraction result for NIC/exclusionary language.
 *
 * Two-pass approach:
 * 1. Rule-based scan of specs/materials text (fast, no API cost)
 * 2. If API key available AND rule-based finds potential exclusions (or >5 specs),
 *    run LLM scan for more nuanced detection
 */
export async function scanForNIC(extraction: ExtractionResult): Promise<NICDetectionResult> {
  const allTexts = [
    ...extraction.specs,
    ...extraction.materials_noted,
    extraction.overall_dimensions,
  ].filter(Boolean);

  // Pass 1: Rule-based scan
  const ruleMatches = scanTextForNIC(allTexts);

  // Pass 2: LLM scan (if API key available and there's meaningful text)
  const apiKey = process.env.ANTHROPIC_API_KEY;
  let llmExclusions: NICExclusion[] = [];
  let llmUsed = false;

  if (apiKey && allTexts.length > 0) {
    try {
      const textBlock = allTexts.slice(0, 50).join("\n");

      const res = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": apiKey,
          "anthropic-version": "2023-06-01",
        },
        body: JSON.stringify({
          model: "claude-haiku-4-20250514",
          max_tokens: 1024,
          messages: [{
            role: "user",
            content: `${NIC_SCAN_PROMPT}\n\nDOCUMENT TEXT:\n${textBlock}`,
          }],
        }),
      });

      if (res.ok) {
        const data = await res.json();
        const text = data.content?.[0]?.text || "";
        const match = text.match(/\{[\s\S]*\}/);
        if (match) {
          const parsed = JSON.parse(match[0]);
          llmExclusions = (parsed.nic_exclusions || []).map((e: Record<string, unknown>) => ({
            item: e.item as string,
            note: e.note as string,
            page: e.page as string | undefined,
            costImpact: 0, // will be computed when we zero out line items
          }));
          llmUsed = true;
        }
      }
    } catch (e) {
      console.warn("[NIC Scanner] LLM scan failed, using rule-based only:", e);
    }
  }

  // Merge rule-based and LLM results
  const ruleExclusions: NICExclusion[] = ruleMatches.map(m => ({
    item: extractItemFromNote(m.text),
    note: m.text,
    page: undefined,
    costImpact: 0,
  }));

  // Deduplicate by note text
  const allExclusions = deduplicateExclusions([...llmExclusions, ...ruleExclusions]);

  return {
    exclusions: allExclusions,
    rawMatches: ruleMatches,
    llmUsed,
  };
}

/**
 * Apply NIC exclusions to line items.
 * Zeroes out cost and marks items that match the exclusion keywords.
 * Returns the modified line items and a cost impact summary.
 */
export function applyNICExclusionsToLineItems(
  lineItems: LineItem[],
  exclusions: NICExclusion[]
): { items: LineItem[]; totalExcluded: number; exclusionCount: number } {
  if (exclusions.length === 0) {
    return { items: lineItems, totalExcluded: 0, exclusionCount: 0 };
  }

  let totalExcluded = 0;
  let exclusionCount = 0;

  const updated = lineItems.map(item => {
    const descLower = item.description.toLowerCase();

    for (const excl of exclusions) {
      const noteLower = excl.note.toLowerCase();
      const itemLower = excl.item.toLowerCase();

      // Check if this line item is semantically related to the exclusion
      // using keyword overlap
      const exclAny = excl as unknown as Record<string, unknown>;
      const isMatch =
        descLower.includes(itemLower.split(" ")[0]) || // first keyword of item matches
        itemLower.includes(descLower.split(" ").slice(-1)[0]) || // last word of description
        (exclAny.related_keywords && // LLM-provided keywords
          (exclAny.related_keywords as string[]).some(
            (kw: string) => descLower.includes(kw.toLowerCase())
          )) ||
        // Fuzzy: check if any significant word in the note appears in the description
        noteLower.split(/\W+/).filter(w => w.length > 4).some(w => descLower.includes(w));

      if (isMatch) {
        const impact = item.totalCost;
        totalExcluded += impact;
        exclusionCount++;

        return {
          ...item,
          nicExcluded: true,
          nicNote: excl.note,
          totalCost: 0,
          unitCost: 0,
          source: "manual" as const,
        };
      }
    }
    return item;
  });

  return { items: updated, totalExcluded, exclusionCount };
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function extractItemFromNote(note: string): string {
  // Try to extract the item being excluded from the note text
  // e.g., "Sidewalk by others — GC scope" → "Sidewalk"
  const beforeBy = note.match(/^([^,\n—–-]{3,30})\s*(?:by\s+others|NIC|not\s+in\s+contract)/i);
  if (beforeBy) return beforeBy[1].trim();

  const afterSee = note.match(/see\s+(.+?)(?:\s*—|\s*,|\s*\.|$)/i);
  if (afterSee) return afterSee[1].trim();

  return note.length > 40 ? note.slice(0, 40) + "..." : note;
}

function deduplicateExclusions(exclusions: NICExclusion[]): NICExclusion[] {
  const seen = new Set<string>();
  return exclusions.filter(e => {
    const key = e.note.toLowerCase().trim().slice(0, 60);
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}
