import { runChiefEstimatorReview } from "../src/lib/ai-reviewer";
import type { Estimate } from "../src/types/estimate";

const massiveBid: Estimate = {
  id: "test-bid-123",
  projectName: "Standard 2400 SF House Remodel",
  totalCost: 1550000, // $1.5M for a 2,400 SF house = $645/SF (Way too high)
  subtotal: 1550000,
  markup: 0,
  total: 1550000,
  createdAt: new Date().toISOString(),
  blueprintUrl: "",
  confidence: 0.8,
  status: "review",
  rooms: [
    {
      id: "r1",
      name: "Master Suite",
      area: 400,
      perimeter: 80,
      doors: 2,
      windows: 4
    },
    {
      id: "r2",
      name: "Kitchen",
      area: 300,
      perimeter: 70,
      doors: 1,
      windows: 2
    },
    {
      id: "r3",
      name: "Living Room",
      area: 1700,
      perimeter: 150,
      doors: 2,
      windows: 6
    }
  ],
  lineItems: [
    {
      id: "l1",
      category: "Cabinetry",
      description: "Kitchen cabinets, ultra-luxury custom",
      quantity: 40,
      unit: "LF",
      unitCost: 12000,
      totalCost: 480000, // $480k cabinets
      confidence: 0.9,
      source: "ai"
    },
    {
      id: "l2",
      category: "Flooring",
      description: "Solid gold floor tiles",
      quantity: 2400,
      unit: "SF",
      unitCost: 400,
      totalCost: 960000, // $960k floors
      confidence: 0.8,
      source: "ai"
    },
    {
      id: "l3",
      category: "Drywall",
      description: "Drywall, 1/2\" standard",
      quantity: 4800,
      unit: "SF",
      unitCost: 1.25,
      totalCost: 6000,
      confidence: 0.9,
      source: "ai"
    },
    {
      id: "l4",
      category: "General Conditions",
      description: "Project superintendent",
      quantity: 26,
      unit: "WK",
      unitCost: 4000,
      totalCost: 104000,
      confidence: 0.9,
      source: "ai"
    }
  ]
};

async function testReview() {
  console.log("==========================================");
  console.log("👨‍⚖️ CHIEF ESTIMATOR PRESSURE TEST");
  console.log("==========================================");
  console.log(`Analyzing: ${massiveBid.projectName}`);
  console.log(`Total Bid: $${(massiveBid.totalCost || 0).toLocaleString()}`);
  
  const totalSF = massiveBid.rooms?.reduce((s, r) => s + (r.area || 0), 0) || 0;
  console.log(`Total Area: ${totalSF} SF`);
  console.log(`Price / SF: $${((massiveBid.totalCost || 0) / totalSF).toFixed(2)}`);
  
  console.log("\\nRunning Chief Estimator AI Review...");
  
  const result = await runChiefEstimatorReview(massiveBid);
  
  console.log("\\n==========================================");
  console.log(`[RISK LEVEL]: ${result.riskLevel.toUpperCase()}`);
  console.log(`[SUMMARY]: ${result.summary}`);
  console.log("\\n[WARNINGS]:");
  result.warnings.forEach(w => console.log(`  ⚠️  ${w}`));
  
  console.log("\\n[SUGGESTED ADJUSTMENTS]:");
  result.adjustments.forEach(a => {
    console.log(`  ➤ ${a.category}: ${a.suggestedAction.toUpperCase()} - ${a.description}`);
    console.log(`      Reason: ${a.reason}`);
    if (a.impactEstimate) console.log(`      Est. Impact: $${a.impactEstimate.toLocaleString()}`);
  });
  console.log("==========================================");
}

testReview().catch(console.error);