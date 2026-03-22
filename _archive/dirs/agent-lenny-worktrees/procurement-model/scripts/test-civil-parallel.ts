import fs from "fs";
import { extractCivilProject } from "../src/lib/civil-extraction";
import { extractFromBlueprint } from "../src/lib/extraction";

async function main() {
    const filePath = "/Users/mfethe/Downloads/Spring Lake Village _ Site Plans.pdf";
    if (!fs.existsSync(filePath)) {
        console.log("Not found");
        return;
    }
    const buffer = fs.readFileSync(filePath);
    const base64 = buffer.toString("base64");
    console.time("Civil Extraction");
    const res = await extractCivilProject(base64, "application/pdf", "test.pdf");
    console.timeEnd("Civil Extraction");
    console.log(res.line_items?.length);
}
main();
