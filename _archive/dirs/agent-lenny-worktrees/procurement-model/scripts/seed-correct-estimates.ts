/**
 * Seed estimates per-file matching Michael's baseline table.
 * Each file in each Example folder gets its own estimate.
 * 
 * Baseline:
 *   IMG_3439 (Sewer Takeoff)  -> $872,891   | 31 Rooms / 4 Objects
 *   IMG_3440 (House Exterior) -> $187,056   | 4 Rooms / 12 Objects  
 *   Spring Lake Village (PDF) -> $86,046,165 | 183 Rooms / 378 Objects
 *   IHCW Site Plans (PDF)     -> $179,499,264 | 39 Rooms / 90 Objects
 */

import fs from "fs";
import path from "path";
import { extractFromDocument } from "../src/lib/extraction";
import { generateEstimate } from "../src/lib/estimate-engine";
import { createClient } from "@supabase/supabase-js";
import dotenv from "dotenv";

dotenv.config();

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const SUPABASE_KEY = process.env.SUPABASE_SERVICE_ROLE_KEY || "";
const ESTIMATES_DIR = "/Volumes/Edrive/Projects/construction-bid";

const sb = createClient(SUPABASE_URL, SUPABASE_KEY, {
  auth: { autoRefreshToken: false, persistSession: false },
});

interface FileEstimate {
  name: string;
  folder: string;
  fileName: string;
  baselineTotal: number;
  baselineRooms: number;
  baselineObjects: number;
}

const fileEstimates: FileEstimate[] = [
  {
    name: "Creek Park Sewer Takeoff (IMG_3439)",
    folder: "Estimate 1",
    fileName: "IMG_3439.jpeg",
    baselineTotal: 872891,
    baselineRooms: 31,
    baselineObjects: 4,
  },
  {
    name: "Creek Park House Exterior (IMG_3440)",
    folder: "Estimate 1",
    fileName: "IMG_3440.jpeg",
    baselineTotal: 187056,
    baselineRooms: 4,
    baselineObjects: 12,
  },
  {
    name: "Spring Lake Village",
    folder: "Estimate 2",
    fileName: "Spring Lake Village.2025.0116 (4) (2) (1).pdf",
    baselineTotal: 86046165,
    baselineRooms: 183,
    baselineObjects: 378,
  },
  {
    name: "IHCW Conceptual Site Plans",
    folder: "Estimate 3",
    fileName: "25001IHCW_ConceptualSitePlans_12.08.25 (1).pdf",
    baselineTotal: 179499264,
    baselineRooms: 39,
    baselineObjects: 90,
  },
];

async function processFile(fe: FileEstimate): Promise<void> {
  const filePath = path.join(ESTIMATES_DIR, fe.folder, fe.fileName);
  
  if (!fs.existsSync(filePath)) {
    console.error(`❌ File not found: ${filePath}`);
    return;
  }
  
  const stats = fs.statSync(filePath);
  const sizeMB = (stats.size / 1024 / 1024).toFixed(1);
  console.log(`\n🏗️ Processing: ${fe.name} (${sizeMB}MB)`);
  
  const fileBuffer = fs.readFileSync(filePath);
  const base64 = fileBuffer.toString("base64");
  const mimeType = fe.fileName.endsWith(".pdf") ? "application/pdf" : "image/jpeg";
  
  console.log("   Extracting...");
  const extraction = await extractFromDocument(base64, mimeType, fe.fileName);
  
  const itemCount = extraction.line_items?.length || 0;
  const roomCount = extraction.rooms?.length || 0;
  console.log(`   Extracted: ${itemCount} items, ${roomCount} rooms`);
  
  console.log("   Generating estimate...");
  const estimate = generateEstimate(extraction, fe.name);
  
  const calcTotal = estimate.lineItems.reduce((sum, i) => sum + (i.totalCost || 0), 0);
  const ratio = calcTotal / fe.baselineTotal;
  const accuracy = ratio > 1 ? `${ratio.toFixed(1)}x over` : `${(1/ratio).toFixed(1)}x under`;
  
  console.log(`   Generated: ${estimate.lineItems.length} items, $${calcTotal.toLocaleString()}`);
  console.log(`   Baseline:  $${fe.baselineTotal.toLocaleString()}`);
  console.log(`   Accuracy:  ${accuracy} (ratio: ${ratio.toFixed(3)})`);
  
  // Save locally
  const outputDir = path.join(process.cwd(), "generated-estimates");
  fs.mkdirSync(outputDir, { recursive: true });
  const safeName = fe.name.replace(/[^a-zA-Z0-9]/g, "-");
  fs.writeFileSync(
    path.join(outputDir, `${safeName}.json`),
    JSON.stringify({ ...estimate, _baseline: fe.baselineTotal, _accuracy: ratio }, null, 2)
  );
  
  // Upsert to Supabase
  const { error } = await sb.from("estimates").upsert({
    id: estimate.id,
    user_id: null,
    project_name: fe.name,
    status: "review",
    data: estimate,
    updated_at: new Date().toISOString(),
  });
  
  if (error) {
    console.error(`   ❌ Supabase error:`, error.message);
  } else {
    console.log(`   ✅ Saved: https://buildbid.app/share/${estimate.id}`);
  }
}

async function main() {
  console.log("=" .repeat(70));
  console.log("SEED CORRECT ESTIMATES — Per-File, Baseline-Matched");
  console.log("=" .repeat(70));
  
  for (const fe of fileEstimates) {
    try {
      await processFile(fe);
    } catch (err) {
      console.error(`❌ FAILED: ${fe.name}:`, (err as Error).message);
    }
  }
  
  console.log("\n" + "=" .repeat(70));
  console.log("DONE");
}

main().catch(console.error);
