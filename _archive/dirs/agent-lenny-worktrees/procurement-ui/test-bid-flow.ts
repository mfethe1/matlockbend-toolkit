/**
 * BuildBid — End-to-End Bid Flow Test Suite
 * Run: npx tsx test-bid-flow.ts
 */

import { generateEstimate } from "./src/lib/estimate-engine";
import { extractFromBlueprint } from "./src/lib/extraction";
import { readFileSync, existsSync } from "fs";
import { join } from "path";

let passed = 0;
let failed = 0;
const results: string[] = [];

function check(label: string, condition: boolean, detail = "") {
  if (condition) {
    passed++;
    results.push(`  ✅ ${label}${detail ? " — " + detail : ""}`);
  } else {
    failed++;
    results.push(`  ❌ FAIL: ${label}${detail ? " — " + detail : ""}`);
  }
}

// ============================================================
// TEST 1: Estimate Engine — 3 different project types
// ============================================================
console.log("\n================================================================");
console.log("TEST 1: ESTIMATE ENGINE — 3 Project Types");
console.log("================================================================");

const testProjects = [
  {
    name: "🏢 Commercial Office Build-Out (4,500 sqft)",
    extraction: {
      rooms: [
        { name: "Open Office", area_sf: 1800, perimeter_lf: 170, doors: 3, windows: 8, room_type: "other" },
        { name: "Conference Room A", area_sf: 400, perimeter_lf: 80, doors: 1, windows: 2, room_type: "other" },
        { name: "Conference Room B", area_sf: 250, perimeter_lf: 63, doors: 1, windows: 1, room_type: "other" },
        { name: "Executive Suite", area_sf: 320, perimeter_lf: 72, doors: 2, windows: 2, room_type: "other" },
        { name: "Break Room / Kitchen", area_sf: 280, perimeter_lf: 67, doors: 1, windows: 1, room_type: "kitchen" },
        { name: "Reception Lobby", area_sf: 350, perimeter_lf: 75, doors: 2, windows: 4, room_type: "living" },
        { name: "Server Room", area_sf: 120, perimeter_lf: 44, doors: 1, windows: 0, room_type: "other" },
        { name: "Restroom M", area_sf: 90, perimeter_lf: 38, doors: 1, windows: 0, room_type: "bathroom" },
        { name: "Restroom F", area_sf: 90, perimeter_lf: 38, doors: 1, windows: 0, room_type: "bathroom" },
      ],
      materials_noted: ["Glass partition walls", "Raised access floor", "Drop ceiling", "LED lighting"],
      overall_dimensions: "150ft x 30ft",
      specs: ["ADA compliant", "HVAC zoned", "Fire suppression"],
    },
    minTotal: 100000,
    maxTotal: 2000000,
  },
  {
    name: "🏠 Residential New Build (2,400 sqft)",
    extraction: {
      rooms: [
        { name: "Master Bedroom", area_sf: 320, perimeter_lf: 72, doors: 1, windows: 2, room_type: "bedroom" },
        { name: "Bedroom 2", area_sf: 180, perimeter_lf: 54, doors: 1, windows: 1, room_type: "bedroom" },
        { name: "Bedroom 3", area_sf: 165, perimeter_lf: 52, doors: 1, windows: 1, room_type: "bedroom" },
        { name: "Living Room", area_sf: 420, perimeter_lf: 82, doors: 2, windows: 3, room_type: "living" },
        { name: "Kitchen", area_sf: 250, perimeter_lf: 64, doors: 1, windows: 1, room_type: "kitchen" },
        { name: "Dining Room", area_sf: 180, perimeter_lf: 54, doors: 1, windows: 1, room_type: "other" },
        { name: "Master Bathroom", area_sf: 120, perimeter_lf: 44, doors: 1, windows: 1, room_type: "bathroom" },
        { name: "Bathroom 2", area_sf: 80, perimeter_lf: 36, doors: 1, windows: 1, room_type: "bathroom" },
        { name: "2-Car Garage", area_sf: 440, perimeter_lf: 84, doors: 1, windows: 0, room_type: "other" },
      ],
      materials_noted: ["Hardwood floors", "Granite countertops", "Vinyl siding"],
      overall_dimensions: "60ft x 40ft",
      specs: ["2x6 framing", "R-21 insulation", "Attached garage"],
    },
    minTotal: 80000,
    maxTotal: 1500000,
  },
  {
    name: "🏭 Warehouse / Industrial Shell (8,000 sqft)",
    extraction: {
      rooms: [
        { name: "Main Warehouse Floor", area_sf: 6400, perimeter_lf: 320, doors: 4, windows: 6, room_type: "other" },
        { name: "Office Mezzanine", area_sf: 800, perimeter_lf: 120, doors: 2, windows: 4, room_type: "other" },
        { name: "Break Room", area_sf: 200, perimeter_lf: 58, doors: 1, windows: 1, room_type: "kitchen" },
        { name: "Restroom", area_sf: 100, perimeter_lf: 40, doors: 1, windows: 0, room_type: "bathroom" },
        { name: "Loading Dock Area", area_sf: 500, perimeter_lf: 90, doors: 3, windows: 0, room_type: "other" },
      ],
      materials_noted: ["Steel frame", "Concrete floor", "Metal roofing", "Loading dock levelers"],
      overall_dimensions: "160ft x 50ft",
      specs: ["18ft clear height", "3-phase electric", "Sprinkler system"],
    },
    minTotal: 200000,
    maxTotal: 5000000,
  },
];

for (const proj of testProjects) {
  console.log(`\n${proj.name}`);
  try {
    const estimate = generateEstimate(proj.extraction as any, {
      markup: 20,
      location: "National Average",
    });

    const total = estimate.totalCost ?? (estimate as any).total ?? 0;
    const lineItems = estimate.lineItems ?? [];

    check("Has UUID", typeof estimate.id === "string" && estimate.id.length > 0);
    check("Has line items", lineItems.length > 0, `${lineItems.length} items`);
    check("Total > $0", total > 0, `$${total.toLocaleString()}`);
    check("Realistic range", total >= proj.minTotal && total <= proj.maxTotal,
      `$${total.toLocaleString()} in [$${proj.minTotal.toLocaleString()}, $${proj.maxTotal.toLocaleString()}]`);
    check("Confidence 0-1", estimate.confidence >= 0 && estimate.confidence <= 1,
      `${(estimate.confidence * 100).toFixed(0)}%`);

    // Category breakdown
    const cats = new Set(lineItems.map((li: any) => li.category));
    console.log(`  📊 Categories: ${[...cats].join(", ")}`);
    console.log(`  💰 Total: $${total.toLocaleString()} | ${lineItems.length} line items`);
    lineItems.slice(0, 3).forEach((li: any) => {
      const itemCost = li.totalCost ?? li.cost ?? li.total ?? 0;
      console.log(`     • ${li.category} / ${li.description || li.name}: $${itemCost.toLocaleString()}`);
    });
  } catch (e: any) {
    check("No crash", false, e.message);
    console.log(`  💥 Error: ${e.message}`);
  }
}

// ============================================================
// TEST 2: Live API Endpoint Contract Tests
// ============================================================
console.log("\n================================================================");
console.log("TEST 2: LIVE API ENDPOINT CONTRACTS");
console.log("================================================================");

async function testEndpoints() {
  const BASE = "https://buildbid.app";
  const endpoints = [
    { method: "GET",  path: "/api/health",  expectStatus: 200, expectKey: "status" },
    { method: "GET",  path: "/api/uploads", expectStatus: 200, expectKey: "total" },
    { method: "POST", path: "/api/upload",  expectStatus: 401, expectKey: "error" },
    { method: "GET",  path: "/",            expectStatus: 200, expectKey: null },
    { method: "GET",  path: "/login",       expectStatus: 200, expectKey: null },
    { method: "GET",  path: "/api/nonexistent", expectStatus: 404, expectKey: null },
  ];

  for (const ep of endpoints) {
    try {
      const res = await fetch(`${BASE}${ep.path}`, {
        method: ep.method,
        redirect: "manual",
        headers: { "User-Agent": "BuildBid-Test/1.0" },
      });
      const status = res.status;
      let body: any = null;
      try { body = await res.json(); } catch (_) {}

      const statusOk = status === ep.expectStatus;
      const keyOk = ep.expectKey ? body && ep.expectKey in body : true;

      check(
        `${ep.method} ${ep.path}`,
        statusOk && keyOk,
        `HTTP ${status}${ep.expectKey && body ? ` | ${ep.expectKey}: ${JSON.stringify(body[ep.expectKey]).slice(0, 40)}` : ""}`
      );
    } catch (e: any) {
      check(`${ep.method} ${ep.path}`, false, `fetch error: ${e.message}`);
    }
  }
}

// ============================================================
// TEST 3: Blueprint Extraction with Sample Image
// ============================================================
console.log("\n================================================================");
console.log("TEST 3: BLUEPRINT EXTRACTION — Sample Image");
console.log("================================================================");

async function testExtraction() {
  const samplePath = join(process.cwd(), "samples/bid-docs/IMG_3439.jpeg");

  if (!existsSync(samplePath)) {
    check("Sample image exists", false, samplePath);
    return;
  }

  check("Sample image exists", true, samplePath);

  const buf = readFileSync(samplePath);
  const base64 = buf.toString("base64");
  const mimeType = "image/jpeg";

  console.log(`  📁 File: ${buf.length.toLocaleString()} bytes`);

  // Check if ANTHROPIC_API_KEY is set
  const apiKey = process.env.ANTHROPIC_API_KEY;
  if (!apiKey || apiKey.includes("your-")) {
    console.log("  ⚠️  ANTHROPIC_API_KEY not set — using mock extraction (production uses real Claude Vision)");

    // Test that mock extraction returns valid data
    try {
      const result = await extractFromBlueprint(base64, mimeType);
      check("Mock extraction returns rooms", result.rooms.length > 0, `${result.rooms.length} rooms`);
      check("Mock has overall_dimensions", typeof result.overall_dimensions === "string");
      check("Mock has materials_noted", Array.isArray(result.materials_noted));

      // Run estimate on extracted data
      const estimate = generateEstimate(result, { markup: 20, location: "National Average" });
      const total = estimate.totalCost ?? (estimate as any).total ?? 0;
      check("Estimate from extraction > $0", total > 0, `$${total.toLocaleString()}`);
      console.log(`  💰 Estimated project value: $${total.toLocaleString()}`);
      console.log(`  🏠 Rooms extracted: ${result.rooms.map(r => r.name).join(", ")}`);
    } catch (e: any) {
      check("Extraction + estimate pipeline", false, e.message);
    }
  } else {
    console.log("  🔑 API key present — calling real Claude Vision...");
    try {
      const result = await extractFromBlueprint(base64, mimeType);
      check("Real extraction returns rooms", result.rooms.length > 0, `${result.rooms.length} rooms`);
      check("Has overall_dimensions", typeof result.overall_dimensions === "string", result.overall_dimensions);

      const estimate = generateEstimate(result, { markup: 20, location: "National Average" });
      const total = estimate.totalCost ?? (estimate as any).total ?? 0;
      check("End-to-end estimate > $0", total > 0, `$${total.toLocaleString()}`);
      console.log(`  💰 AI Estimate: $${total.toLocaleString()}`);
    } catch (e: any) {
      check("Real extraction pipeline", false, e.message);
    }
  }
}

// ============================================================
// Run all async tests then print summary
// ============================================================
(async () => {
  await testEndpoints();
  await testExtraction();

  console.log("\n================================================================");
  console.log("TEST SUMMARY");
  console.log("================================================================");
  results.forEach(r => console.log(r));
  console.log(`\n  Total: ${passed + failed} | ✅ ${passed} passed | ${failed > 0 ? "❌" : "✅"} ${failed} failed`);

  if (failed > 0) {
    console.log("\n⚠️  ACTION REQUIRED — see failures above");
    process.exit(1);
  } else {
    console.log("\n🚀 ALL TESTS PASSED — BuildBid is ready for users");
    process.exit(0);
  }
})();
