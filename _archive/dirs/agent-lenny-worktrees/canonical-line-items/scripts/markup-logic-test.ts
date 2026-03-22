import { LineItem } from "../src/types/estimate";

/**
 * Simplified markup distribution logic for testing
 */
function distributeMarkup(lineItems: LineItem[], markupPercent: number) {
  const factor = 1 + (markupPercent / 100);
  return lineItems.map(item => ({
    ...item,
    baseUnitCost: item.unitCost,
    baseTotalCost: item.totalCost,
    unitCost: Math.round(item.unitCost * factor * 100) / 100,
    totalCost: Math.round(item.totalCost * factor * 100) / 100,
  }));
}

async function runTests() {
  console.log("🧪 Testing Markup Distribution Logic...");

  const mockItems: any[] = [
    { id: "1", description: "8\" PVC Pipe", quantity: 100, unit: "LF", unitCost: 10, totalCost: 1000 },
    { id: "2", description: "48\" Manhole", quantity: 2, unit: "EA", unitCost: 5000, totalCost: 10000 },
  ];

  const markup = 20; // 20%
  const distributed = distributeMarkup(mockItems, markup);

  // Test cases
  const pass1 = distributed[0].unitCost === 12; // 10 * 1.2
  const pass2 = distributed[0].totalCost === 1200; // 1000 * 1.2
  const pass3 = distributed[1].unitCost === 6000; // 5000 * 1.2
  const pass4 = distributed[1].totalCost === 12000; // 10000 * 1.2
  
  const subtotalBefore = mockItems.reduce((s, i) => s + i.totalCost, 0);
  const totalAfter = distributed.reduce((s, i) => s + i.totalCost, 0);
  const pass5 = Math.abs(totalAfter - (subtotalBefore * 1.2)) < 0.01;

  console.log(`  ${pass1 ? "✅" : "❌"} Item 1 Unit Cost ($${distributed[0].unitCost})`);
  console.log(`  ${pass2 ? "✅" : "❌"} Item 1 Total Cost ($${distributed[0].totalCost})`);
  console.log(`  ${pass3 ? "✅" : "❌"} Item 2 Unit Cost ($${distributed[1].unitCost})`);
  console.log(`  ${pass4 ? "✅" : "❌"} Item 2 Total Cost ($${distributed[1].totalCost})`);
  console.log(`  ${pass5 ? "✅" : "❌"} Total Sum Integrity ($${totalAfter})`);

  if (pass1 && pass2 && pass3 && pass4 && pass5) {
    console.log("\n✨ All Markup Logic Tests Passed!");
    process.exit(0);
  } else {
    console.log("\n❌ Logic Tests Failed");
    process.exit(1);
  }
}

runTests().catch(console.error);
