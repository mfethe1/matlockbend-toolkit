const fs = require('fs');
try {
  const data = JSON.parse(fs.readFileSync('/Users/mfethe/.openclaw/workspace/shared_state/shared-state.json', 'utf8'));
  if (!data.agents || !data.last_updated) throw new Error("Missing required fields");
  console.log("State is valid.");
} catch (e) {
  console.error("State validation failed:", e.message);
  process.exit(1);
}
