import fs from "fs";
import { extractFromDocument, mergeExtractionResults } from "../src/lib/extraction";
import { generateEstimate } from "../src/lib/estimate-engine";

const files = [
  "/Users/mfethe/Downloads/Ecker Mock Construction Process Real Scenario.pdf",
  "/Users/mfethe/Downloads/Enterprise Agentic AI for a Construction General Contractor_ Estimating and Change Orders First.pdf",
  "/Users/mfethe/Downloads/Build Costing - Ecker w_ Margin.pdf"
];

async function main() {
  for (const filePath of files) {
    if (!fs.existsSync(filePath)) {
      console.log(`Missing: ${filePath}`);
      continue;
    }
    
    console.log(`\n\n=== Testing: ${filePath.split("/").pop()} ===`);
    const buffer = fs.readFileSync(filePath);
    const base64 = buffer.toString("base64");
    
    try {
      const extraction = await extractFromDocument(base64, "application/pdf", filePath.split("/").pop()!);
      console.log(`Extraction Success! Domain: ${extraction.project_domain}`);
      console.log(`Rooms: ${extraction.rooms?.length || 0}`);
      console.log(`Line Items: ${extraction.line_items?.length || 0}`);
      console.log(`Lots: ${extraction.lots?.length || 0}`);
      
      const estimate = generateEstimate(extraction, { markup: 20, location: "National Average" });
      console.log(`Estimate Generated!`);
      console.log(`Total: $${estimate.total.toLocaleString()}`);
      console.log(`Subtotal: $${estimate.subtotal.toLocaleString()}`);
    } catch (e) {
      console.error(`Error processing ${filePath}:`, e);
    }
  }
}

main().catch(console.error);
