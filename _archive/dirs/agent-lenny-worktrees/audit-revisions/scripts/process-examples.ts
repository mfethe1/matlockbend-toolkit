/**
 * Process all 3 estimate examples through the REAL extraction + estimate pipeline.
 * Uses built-in PDF chunking, JSON repair, and civil routing.
 *
 * Usage: npx tsx scripts/process-examples.ts
 */

import fs from "fs";
import path from "path";
import { extractFromDocument, mergeExtractionResults, type ExtractionResult } from "../src/lib/extraction";
import { generateEstimate } from "../src/lib/estimate-engine";

import dotenv from "dotenv";
dotenv.config({ path: ".env.local" });

// Prevent unhandled rejections from silently killing the process
process.on("unhandledRejection", (reason, promise) => {
  console.error("[UNHANDLED REJECTION]", reason);
  // Don't exit — let the try-catch in the main loop handle it
});

const ESTIMATES_DIR = "E:\\Projects\\construction-bid";
const OUTPUT_DIR = path.join(process.cwd(), "generated-estimates");

interface EstimateInput {
  name: string;
  folder: string;
  files: string[];
}

const estimates: EstimateInput[] = [
  {
    name: "Creek Park Sanitary Sewer",
    folder: "Estimate 1",
    files: ["IMG_3439.jpeg", "IMG_3440.jpeg"],
  },
  {
    name: "Spring Lake Village",
    folder: "Estimate 2",
    files: ["Spring Lake Village.2025.0116 (4) (2) (1).pdf"],
  },
  {
    name: "Conceptual Site Plans",
    folder: "Estimate 3",
    files: ["25001IHCW_ConceptualSitePlans_12.08.25 (1).pdf"],
  },
];

async function processEstimate(input: EstimateInput): Promise<object | null> {
  console.log(`\n${"=".repeat(70)}`);
  console.log(`🏗️  PROCESSING: ${input.name}`);
  console.log(`${"=".repeat(70)}`);

  const extractions: ExtractionResult[] = [];

  for (const fileName of input.files) {
    const filePath = path.join(ESTIMATES_DIR, input.folder, fileName);
    const stats = fs.statSync(filePath);
    const sizeMB = (stats.size / 1024 / 1024).toFixed(1);

    console.log(`\n📄 Reading: ${fileName} (${sizeMB}MB)`);

    const bytes = fs.readFileSync(filePath);
    const base64 = bytes.toString("base64");
    const ext = path.extname(fileName).toLowerCase();
    const mimeMap: Record<string, string> = {
      ".jpeg": "image/jpeg", ".jpg": "image/jpeg",
      ".png": "image/png", ".pdf": "application/pdf",
    };
    const mimeType = mimeMap[ext] || "application/octet-stream";

    console.log(`🤖 Extracting via Claude Vision API...`);
    const startTime = Date.now();

    try {
      // extractFromDocument now handles PDF chunking internally
      const extraction = await extractFromDocument(base64, mimeType, fileName);
      const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
      console.log(`✅ Extraction complete (${elapsed}s)`);
      console.log(`   Rooms: ${extraction.rooms?.length || 0}`);
      console.log(`   Line items: ${extraction.line_items?.length || 0}`);
      console.log(`   Domain: ${extraction.project_domain || "unknown"}`);
      if (extraction.warnings?.length) {
        console.log(`   ⚠️ Warnings: ${extraction.warnings.join("; ")}`);
      }
      extractions.push(extraction);
    } catch (err) {
      const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
      console.error(`❌ Extraction failed (${elapsed}s):`, err instanceof Error ? err.message : err);
    }
  }

  if (extractions.length === 0) {
    console.error(`❌ No extractions succeeded for ${input.name}`);
    return null;
  }

  // Merge multi-file extractions
  const merged = mergeExtractionResults(extractions);
  console.log(`\n📊 Merged extraction for ${input.name}:`);
  console.log(`   Total rooms: ${merged.rooms?.length || 0}`);
  console.log(`   Total line items: ${merged.line_items?.length || 0}`);
  console.log(`   Domain: ${merged.project_domain || "unknown"}`);

  // Generate estimate
  console.log(`\n💰 Generating estimate...`);
  const estimate = generateEstimate(merged, {
    markup: 15,
    location: "Indianapolis, IN",
  });

  // Output results
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  const slug = input.name.replace(/[^a-zA-Z0-9]/g, "-");
  fs.writeFileSync(path.join(OUTPUT_DIR, `${slug}.json`), JSON.stringify(estimate, null, 2));

  // Print summary
  console.log(`\n${"─".repeat(70)}`);
  console.log(`💼 ESTIMATE: ${estimate.projectName || input.name}`);
  console.log(`${"─".repeat(70)}`);
  console.log(`   ID: ${estimate.id}`);
  console.log(`   Line Items: ${estimate.lineItems?.length || 0}`);

  const byCategory: Record<string, { count: number; total: number }> = {};
  for (const item of estimate.lineItems || []) {
    const cat = item.category || "Uncategorized";
    if (!byCategory[cat]) byCategory[cat] = { count: 0, total: 0 };
    byCategory[cat].count++;
    byCategory[cat].total += item.totalCost || 0;
  }

  console.log(`\n   CATEGORY BREAKDOWN:`);
  Object.entries(byCategory)
    .sort((a, b) => b[1].total - a[1].total)
    .forEach(([cat, data]) => {
      console.log(`     ${cat.padEnd(25)} ${String(data.count).padStart(3)} items   $${data.total.toLocaleString("en-US", { maximumFractionDigits: 0 }).padStart(12)}`);
    });

  const subtotal = estimate.lineItems?.reduce((s: number, i: { totalCost?: number }) => s + (i.totalCost || 0), 0) || 0;
  console.log(`\n   SUBTOTAL:      $${subtotal.toLocaleString("en-US", { maximumFractionDigits: 0 }).padStart(12)}`);
  console.log(`   + 15% MARKUP:  $${(subtotal * 1.15).toLocaleString("en-US", { maximumFractionDigits: 0 }).padStart(12)}`);
  console.log(`   📁 Saved to generated-estimates/${slug}.json`);

  return estimate;
}

async function main() {
  console.log("\n╔══════════════════════════════════════════════════════════════╗");
  console.log("║  BuildBid — Real Estimate Pipeline v2                       ║");
  console.log("║  Civil cost DB + JSON repair + PDF chunking + smart routing  ║");
  console.log("╚══════════════════════════════════════════════════════════════╝");
  console.log(`\n  Anthropic Key: ${process.env.ANTHROPIC_API_KEY ? "✅" : "❌"}`);
  console.log(`  fal.ai Key:    ${process.env.FAL_KEY ? "✅" : "❌"}`);
  console.log(`  Timestamp:     ${new Date().toLocaleString()}\n`);

  const results: Array<{ name: string; ok: boolean }> = [];

  for (let i = 0; i < estimates.length; i++) {
    const est = estimates[i];
    try {
      const result = await processEstimate(est);
      results.push({ name: est.name, ok: !!result });
    } catch (err) {
      console.error(`\n❌ FAILED: ${est.name}`, err);
      results.push({ name: est.name, ok: false });
    }
    // Pause between estimates to let API rate limits recover
    if (i < estimates.length - 1) {
      console.log("\n⏳ Pausing 5s before next estimate...");
      await new Promise(r => setTimeout(r, 5000));
    }
  }

  console.log("\n\n" + "═".repeat(70));
  console.log("🏁 RESULTS");
  console.log("═".repeat(70));
  for (const r of results) {
    console.log(`  ${r.ok ? "✅" : "❌"} ${r.name}`);
  }
}

main().catch(console.error);
