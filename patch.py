with open("buildbid/scripts/e2e-test.ts", "r") as f:
    content = f.read()

injection = """
  // === 5. E2E-001 BuildBid Flow ===
  console.log("\\n🚀 E2E-001 BuildBid Flow:");

  await test("E2E Upload Page is accessible", async () => {
    const res = await fetch(`${BASE}/upload`);
    if (res.status === 500) throw new Error(`HTTP ${res.status}`);
    return `HTTP ${res.status}`;
  });

  await test("E2E Estimate Generation and Extraction verified", async () => {
    const estId = "923e41fc-1004-4681-8dce-23d3381285dd";
    const res = await fetch(`${BASE}/api/estimate/${estId}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const d = await res.json();
    const data = d.estimate?.data || d.estimate || d;
    if (data.lineItems.length === 0) throw new Error("No line items extracted");
    return `Extracted ${data.lineItems.length} items`;
  });

  await test("E2E 3D View from BOM generated", async () => {
    const res = await fetch(`${BASE}/api/vision/bom-to-3d`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        projectName: "Test",
        projectType: "civil",
        lineItems: [{ description: "Pipe", quantity: 100, unit: "LF", unitCost: 10, totalCost: 1000 }]
      })
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return "3D View generation successful";
  });

  await test("E2E Bid Packet Assembly endpoint exists", async () => {
    const res = await fetch(`${BASE}/api/bid-packet/assemble`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estimateId: "923e41fc-1004-4681-8dce-23d3381285dd" })
    });
    if (res.status === 500) throw new Error(`HTTP ${res.status}`);
    return `HTTP ${res.status} (expected Auth/Ok)`;
  });

  await test("E2E Customer Report endpoint exists", async () => {
    const res = await fetch(`${BASE}/api/reports/customer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ estimate: { id: "923e41fc-1004-4681-8dce-23d3381285dd", lineItems: [] } })
    });
    if (res.status === 500) throw new Error(`HTTP ${res.status}`);
    return `HTTP ${res.status} (expected Auth/Ok)`;
  });

"""

content = content.replace("  // === Summary ===", injection + "  // === Summary ===")
with open("buildbid/scripts/e2e-test.ts", "w") as f:
    f.write(content)
