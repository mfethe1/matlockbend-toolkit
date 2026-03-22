interface Room {
  id: string;
  name: string;
  area: number;
}

interface LineItem {
  description: string;
  category: string;
  totalCost: number;
}

function testLayoutMatching(rooms: Room[], lineItems: LineItem[]) {
  const objects = rooms.map(room => {
    const roomNameLower = room.name.toLowerCase();
    const roomItems = lineItems.filter(li =>
      li.description?.toLowerCase().includes(roomNameLower) ||
      li.category?.toLowerCase().includes(roomNameLower)
    );
    const roomCost = roomItems.reduce((s, li) => s + (li.totalCost ?? 0), 0);
    return { name: room.name, cost: roomCost };
  });
  return objects;
}

async function runTests() {
  console.log("🧪 Testing 3D Layout Cost Matching...");

  const mockRooms: Room[] = [
    { id: "r1", name: "Lot 1", area: 8000 },
    { id: "r2", name: "Lot 2", area: 7500 },
  ];

  const mockItems: LineItem[] = [
    { description: "Excavation for Lot 1", category: "Earthwork", totalCost: 5000 },
    { description: "Foundation for Lot 1", category: "Concrete", totalCost: 15000 },
    { description: "General Paving", category: "Surfaces", totalCost: 10000 },
  ];

  const results = testLayoutMatching(mockRooms, mockItems);

  const pass1 = results[0].cost === 20000; // Lot 1 cost correctly summed
  const pass2 = results[1].cost === 0; // Lot 2 has no specific items

  console.log(`  ${pass1 ? "✅" : "❌"} Lot 1 Cost Correct ($${results[0].cost})`);
  console.log(`  ${pass2 ? "✅" : "❌"} Lot 2 Cost Correct ($${results[1].cost})`);

  if (pass1 && pass2) {
    console.log("\n✨ 3D Layout Matching Tests Passed!");
    process.exit(0);
  } else {
    console.log("\n❌ 3D Layout Tests Failed");
    process.exit(1);
  }
}

runTests().catch(console.error);
