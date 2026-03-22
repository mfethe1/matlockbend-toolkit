import fs from "node:fs";
import path from "node:path";

type BacklogItem = {
  lineNumber: number;
  rawLine: string;
  text: string;
  metadata: Record<string, string>;
  missingFields: string[];
};

const ROOT = process.cwd();
const BACKLOG_PATH = path.join(ROOT, "REVIEW-BACKLOG.md");
const REPORT_PATH = path.join(ROOT, "reports", "backlog-sla", "latest.md");

const REQUIRED_FIELDS = ["priority", "owner", "due_sprint"] as const;

function parseMetadataFromLine(line: string): Record<string, string> {
  const out: Record<string, string> = {};
  const parts = line.split("|").map((p) => p.trim());

  for (let i = 1; i < parts.length; i += 1) {
    const m = parts[i].match(/^([a-zA-Z_]+)\s*=\s*(.+)$/);
    if (!m) continue;
    out[m[1].toLowerCase()] = m[2].trim();
  }

  return out;
}

function parseOpenItems(markdown: string): BacklogItem[] {
  const lines = markdown.split(/\r?\n/);
  const items: BacklogItem[] = [];

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const open = line.match(/^\s*- \[ \] (.+)$/);
    if (!open) continue;

    const textPart = open[1].split("|")[0].trim();
    const metadata = parseMetadataFromLine(open[1]);
    const missingFields = REQUIRED_FIELDS.filter((f) => !metadata[f]);

    items.push({
      lineNumber: i + 1,
      rawLine: line,
      text: textPart,
      metadata,
      missingFields,
    });
  }

  return items;
}

function inferFromSection(section: string): Partial<Record<(typeof REQUIRED_FIELDS)[number], string>> {
  const lower = section.toLowerCase();
  const inferred: Partial<Record<(typeof REQUIRED_FIELDS)[number], string>> = {};

  if (lower.includes("sprint 1")) {
    inferred.due_sprint = "SPRINT-1";
    inferred.priority = "P1";
  } else if (lower.includes("sprint 2")) {
    inferred.due_sprint = "SPRINT-2";
    inferred.priority = "P2";
  } else if (lower.includes("p1")) {
    inferred.priority = "P1";
    inferred.due_sprint = "BACKLOG";
  } else if (lower.includes("p2")) {
    inferred.priority = "P2";
    inferred.due_sprint = "BACKLOG";
  }

  inferred.owner = "@unassigned";

  return inferred;
}

function normalizeBacklog(markdown: string): { content: string; changed: boolean } {
  const lines = markdown.split(/\r?\n/);
  let currentH2 = "";
  let currentH3 = "";
  let changed = false;

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];

    if (/^##\s+/.test(line)) {
      currentH2 = line;
      currentH3 = "";
      continue;
    }

    if (/^###\s+/.test(line)) {
      currentH3 = line;
      continue;
    }

    const m = line.match(/^(\s*- \[ \] .+?)(\s*)$/);
    if (!m) continue;

    const base = m[1];
    const meta = parseMetadataFromLine(base.replace(/^\s*- \[ \] /, ""));
    const inferred = inferFromSection(`${currentH2} ${currentH3}`);

    const nextMeta: Record<string, string> = { ...meta };
    for (const field of REQUIRED_FIELDS) {
      if (!nextMeta[field] || nextMeta[field] === "needs-metadata") {
        const val = inferred[field] ?? "needs-metadata";
        nextMeta[field] = val;
      }
    }

    if (!nextMeta.last_updated) {
      nextMeta.last_updated = "needs-metadata";
    }

    const taskText = base.replace(/^\s*- \[ \] /, "").split("|")[0].trim();
    const normalized =
      `- [ ] ${taskText} | priority=${nextMeta.priority} | owner=${nextMeta.owner} | due_sprint=${nextMeta.due_sprint} | last_updated=${nextMeta.last_updated}`;

    if (normalized !== line.trim()) {
      lines[i] = normalized;
      changed = true;
    }
  }

  return { content: lines.join("\n"), changed };
}

function priorityThresholdHours(priority: string | undefined): number | null {
  if (!priority) return null;
  const p = priority.trim().toUpperCase();
  if (p === "P0") return 6;
  if (p === "P1") return 24;
  return null;
}

function renderReport(items: BacklogItem[]): string {
  const now = new Date();

  let missingMetaCount = 0;
  let breachCount = 0;
  let needsTimestampCount = 0;

  const rows: string[] = [];

  for (const item of items) {
    const priority = item.metadata.priority ?? "needs-metadata";
    const owner = item.metadata.owner ?? "needs-metadata";
    const dueSprint = item.metadata.due_sprint ?? "needs-metadata";
    const lastUpdatedRaw = item.metadata.last_updated;
    const threshold = priorityThresholdHours(priority);

    let status = "ok";

    if (item.missingFields.length > 0) {
      status = `needs metadata: ${item.missingFields.join(", ")}`;
      missingMetaCount += 1;
    } else if (!lastUpdatedRaw || lastUpdatedRaw === "needs-metadata") {
      status = "needs metadata: last_updated";
      needsTimestampCount += 1;
    } else if (threshold != null) {
      const updated = new Date(lastUpdatedRaw);
      if (Number.isNaN(updated.getTime())) {
        status = "needs metadata: invalid last_updated";
        needsTimestampCount += 1;
      } else {
        const ageHours = (now.getTime() - updated.getTime()) / (1000 * 60 * 60);
        if (ageHours > threshold) {
          status = `SLA breach (${ageHours.toFixed(1)}h > ${threshold}h)`;
          breachCount += 1;
        }
      }
    }

    rows.push(
      `| ${item.lineNumber} | ${escapePipe(item.text)} | ${priority} | ${owner} | ${dueSprint} | ${lastUpdatedRaw ?? "-"} | ${status} |`,
    );
  }

  const lines: string[] = [];
  lines.push("# Backlog SLA Report");
  lines.push(`Generated: ${now.toISOString()}`);
  lines.push("");
  lines.push("## Summary");
  lines.push(`- Open items: ${items.length}`);
  lines.push(`- SLA breaches: ${breachCount}`);
  lines.push(`- Missing required metadata (priority/owner/due_sprint): ${missingMetaCount}`);
  lines.push(`- Missing/invalid timestamp metadata: ${needsTimestampCount}`);
  lines.push("");
  lines.push("SLA rules enforced:");
  lines.push("- P0 untouched > 6h => breach");
  lines.push("- P1 untouched > 24h => breach");
  lines.push("- If metadata is incomplete, item is marked `needs metadata`");
  lines.push("");
  lines.push("## Items");
  lines.push("| Line | Item | Priority | Owner | Due Sprint | Last Updated | Status |");
  lines.push("|---:|---|---|---|---|---|---|");
  lines.push(...rows);
  lines.push("");
  lines.push("## Normalization");
  lines.push("Run `npm run backlog:normalize` to add machine-readable metadata placeholders.");

  return lines.join("\n");
}

function escapePipe(s: string): string {
  return s.replace(/\|/g, "\\|");
}

function run(): void {
  const mode = process.argv.includes("--normalize") ? "normalize" : "sla";
  const backlog = fs.readFileSync(BACKLOG_PATH, "utf8");

  if (mode === "normalize") {
    const normalized = normalizeBacklog(backlog);
    if (normalized.changed) {
      fs.writeFileSync(BACKLOG_PATH, normalized.content, "utf8");
      console.log(`Normalized backlog metadata in ${BACKLOG_PATH}`);
    } else {
      console.log("No normalization changes needed.");
    }
    return;
  }

  const items = parseOpenItems(backlog);
  const report = renderReport(items);
  fs.mkdirSync(path.dirname(REPORT_PATH), { recursive: true });
  fs.writeFileSync(REPORT_PATH, report, "utf8");
  console.log(`Wrote SLA report: ${REPORT_PATH}`);
}

run();
