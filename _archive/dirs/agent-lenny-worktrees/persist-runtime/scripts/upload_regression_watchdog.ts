import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";


type WatchdogCheck = {
  name: string;
  status: "PASS" | "FAIL" | "N/A";
  details: string;
  expectedStatus?: number;
  actualStatus?: number;
  durationMs?: number;
};

type WatchdogRun = {
  timestamp: string;
  mode: "passive" | "live";
  baseUrl: string;
  checks: WatchdogCheck[];
  smallFile: {
    attempted: boolean;
    passed: boolean;
  };
};

type WatchdogSummary = {
  generatedAt: string;
  mode: "passive" | "live";
  overall: "PASS" | "FAIL" | "N/A";
  rollingWindowHours: number;
  rollingSmallFile: {
    attempts: number;
    passes: number;
    successRate: number | null;
    alert: boolean;
  };
  latestRun: WatchdogRun;
};

const ROOT = path.resolve(__dirname, "..");
const REPORT_DIR = path.join(ROOT, "reports", "upload-watchdog");
const HISTORY_PATH = path.join(REPORT_DIR, "history.jsonl");
const LATEST_MD_PATH = path.join(REPORT_DIR, "latest.md");
const LATEST_JSON_PATH = path.join(REPORT_DIR, "latest.json");
const BACKLOG_PATH = path.join(ROOT, "REVIEW-BACKLOG.md");

const LIVE_MODE = process.env.UPLOAD_WATCHDOG_LIVE === "1";
const BASE_URL = process.env.UPLOAD_WATCHDOG_BASE_URL || process.env.SITE_URL || "https://buildbid.app";
const TOKEN = process.env.UPLOAD_WATCHDOG_TOKEN || process.env.TEST_BEARER_TOKEN || "";
const WINDOW_HOURS = Number(process.env.UPLOAD_WATCHDOG_WINDOW_HOURS || "24");

function nowIso(): string {
  return new Date().toISOString();
}

async function postUpload(formData: FormData, authToken?: string): Promise<{ status: number; durationMs: number; bodyText: string }> {
  const start = Date.now();
  const headers: Record<string, string> = {};
  if (authToken) headers.Authorization = `Bearer ${authToken}`;

  const res = await fetch(`${BASE_URL}/api/upload`, {
    method: "POST",
    headers,
    body: formData,
  });

  return {
    status: res.status,
    durationMs: Date.now() - start,
    bodyText: await res.text(),
  };
}

function tinyPdfBlob(): Blob {
  const content = `%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R>>endobj\nxref\n0 4\n0000000000 65535 f\n0000000009 00000 n\n0000000058 00000 n\n0000000115 00000 n\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n183\n%%EOF`;
  return new Blob([content], { type: "application/pdf" });
}

async function runLiveChecks(): Promise<WatchdogRun> {
  const checks: WatchdogCheck[] = [];

  // Guard 1: unauthenticated requests must be rejected.
  {
    const fd = new FormData();
    fd.append("file", tinyPdfBlob(), "watchdog-unauth.pdf");
    try {
      const res = await postUpload(fd);
      checks.push({
        name: "Unauthenticated upload is rejected",
        status: res.status === 401 ? "PASS" : "FAIL",
        details: res.status === 401 ? "Returned expected 401." : `Expected 401, got ${res.status}.`,
        expectedStatus: 401,
        actualStatus: res.status,
        durationMs: res.durationMs,
      });
    } catch (err: any) {
      checks.push({
        name: "Unauthenticated upload is rejected",
        status: "FAIL",
        details: `Network error: ${err?.message || String(err)}`,
      });
    }
  }

  // Guard 2: malformed tokens must be rejected.
  {
    const fd = new FormData();
    fd.append("file", tinyPdfBlob(), "watchdog-bad-token.pdf");
    try {
      const res = await postUpload(fd, "not-a-valid-jwt");
      checks.push({
        name: "Malformed token upload is rejected",
        status: res.status === 401 ? "PASS" : "FAIL",
        details: res.status === 401 ? "Returned expected 401." : `Expected 401, got ${res.status}.`,
        expectedStatus: 401,
        actualStatus: res.status,
        durationMs: res.durationMs,
      });
    } catch (err: any) {
      checks.push({
        name: "Malformed token upload is rejected",
        status: "FAIL",
        details: `Network error: ${err?.message || String(err)}`,
      });
    }
  }

  // Critical path: authenticated tiny PDF upload should complete successfully.
  if (!TOKEN) {
    checks.push({
      name: "Authenticated small-file upload succeeds",
      status: "N/A",
      details: "Skipped because UPLOAD_WATCHDOG_TOKEN/TEST_BEARER_TOKEN is not set.",
    });
  } else {
    const fd = new FormData();
    fd.append("file", tinyPdfBlob(), `watchdog-small-${Date.now()}.pdf`);
    try {
      const res = await postUpload(fd, TOKEN);
      const ok = res.status === 200;
      let details = ok ? "Returned 200." : `Expected 200, got ${res.status}.`;

      if (!ok && res.bodyText) {
        const bodyTail = res.bodyText.length > 240 ? `...${res.bodyText.slice(-240)}` : res.bodyText;
        details += ` Body tail: ${bodyTail.replace(/\s+/g, " ")}`;
      }

      checks.push({
        name: "Authenticated small-file upload succeeds",
        status: ok ? "PASS" : "FAIL",
        details,
        expectedStatus: 200,
        actualStatus: res.status,
        durationMs: res.durationMs,
      });
    } catch (err: any) {
      checks.push({
        name: "Authenticated small-file upload succeeds",
        status: "FAIL",
        details: `Network error: ${err?.message || String(err)}`,
      });
    }
  }

  const smallFileCheck = checks.find((c) => c.name === "Authenticated small-file upload succeeds");

  return {
    timestamp: nowIso(),
    mode: "live",
    baseUrl: BASE_URL,
    checks,
    smallFile: {
      attempted: Boolean(TOKEN),
      passed: smallFileCheck?.status === "PASS",
    },
  };
}

function runPassiveCheck(): WatchdogRun {
  return {
    timestamp: nowIso(),
    mode: "passive",
    baseUrl: BASE_URL,
    checks: [
      {
        name: "Upload watchdog live checks",
        status: "N/A",
        details:
          "Passive mode only. Set UPLOAD_WATCHDOG_LIVE=1 (and UPLOAD_WATCHDOG_TOKEN for authenticated path) to run network upload smoke checks.",
      },
    ],
    smallFile: {
      attempted: false,
      passed: false,
    },
  };
}

function parseHistory(content: string): WatchdogRun[] {
  return content
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      try {
        return JSON.parse(line) as WatchdogRun;
      } catch {
        return null;
      }
    })
    .filter((x): x is WatchdogRun => Boolean(x));
}

function computeRolling(runHistory: WatchdogRun[], windowHours: number): { attempts: number; passes: number; successRate: number | null; alert: boolean } {
  const cutoff = Date.now() - windowHours * 60 * 60 * 1000;
  const recent = runHistory.filter((r) => new Date(r.timestamp).getTime() >= cutoff && r.mode === "live" && r.smallFile.attempted);
  const attempts = recent.length;
  const passes = recent.filter((r) => r.smallFile.passed).length;
  const successRate = attempts > 0 ? Number(((passes / attempts) * 100).toFixed(2)) : null;
  const alert = successRate !== null && successRate < 100;
  return { attempts, passes, successRate, alert };
}

function overallFromChecks(checks: WatchdogCheck[]): "PASS" | "FAIL" | "N/A" {
  const hasFail = checks.some((c) => c.status === "FAIL");
  if (hasFail) return "FAIL";
  const hasPass = checks.some((c) => c.status === "PASS");
  return hasPass ? "PASS" : "N/A";
}

function renderMarkdown(summary: WatchdogSummary): string {
  const lines: string[] = [];
  lines.push("# Upload Regression Watchdog");
  lines.push("");
  lines.push(`- **Generated (UTC):** ${summary.generatedAt}`);
  lines.push(`- **Mode:** ${summary.mode}`);
  lines.push(`- **Base URL:** ${summary.latestRun.baseUrl}`);
  lines.push(`- **Overall:** **${summary.overall}**`);
  lines.push("");

  const rolling = summary.rollingSmallFile;
  const rateLabel = rolling.successRate === null ? "n/a" : `${rolling.successRate}% (${rolling.passes}/${rolling.attempts})`;
  lines.push("## Rolling Small-file Upload Success");
  lines.push(`- Window: last ${summary.rollingWindowHours} hour(s)`);
  lines.push(`- Success rate: **${rateLabel}**`);
  lines.push(`- Alert: ${rolling.alert ? "🚨 SUCCESS RATE BELOW 100%" : "none"}`);
  lines.push("");

  lines.push("## Latest Run Checks");
  lines.push("");
  lines.push("| Check | Status | Details |");
  lines.push("|---|---|---|");
  for (const check of summary.latestRun.checks) {
    lines.push(`| ${check.name} | ${check.status} | ${check.details.replace(/\|/g, "\\|")} |`);
  }

  lines.push("");
  lines.push("## Runbook");
  lines.push("- Triage guide: `docs/runbooks/upload-watchdog-triage.md`");

  return lines.join("\n");
}

function updateBacklog(existing: string, summary: WatchdogSummary): string {
  const startMarker = "<!-- upload-watchdog:start -->";
  const endMarker = "<!-- upload-watchdog:end -->";

  const rolling = summary.rollingSmallFile;
  const rateLabel = rolling.successRate === null ? "n/a" : `${rolling.successRate}% (${rolling.passes}/${rolling.attempts})`;
  const state = summary.overall === "FAIL" || rolling.alert ? "- [ ]" : "- [x]";
  const iso = summary.generatedAt;

  const block = [
    startMarker,
    "## 🔁 Upload Regression Watchdog",
    `${state} Hourly upload watchdog latest run (${summary.mode} mode): overall=${summary.overall}, small-file success=${rateLabel}` +
      ` | priority=P0 | owner=@qa | due_sprint=SPRINT-1 | last_updated=${iso}`,
    "- Run command: `npm run watchdog:upload` (set `UPLOAD_WATCHDOG_LIVE=1` for live checks).",
    "- Report: `reports/upload-watchdog/latest.md`",
    "- Triage: `docs/runbooks/upload-watchdog-triage.md`",
    endMarker,
  ].join("\n");

  if (existing.includes(startMarker) && existing.includes(endMarker)) {
    const pattern = new RegExp(`${startMarker}[\\s\\S]*?${endMarker}`, "m");
    return existing.replace(pattern, block);
  }

  const insertionPoint = existing.indexOf("## 🚨 REGRESSIONS");
  if (insertionPoint >= 0) {
    return `${existing.slice(0, insertionPoint)}${block}\n\n${existing.slice(insertionPoint)}`;
  }

  return `${existing.trimEnd()}\n\n${block}\n`;
}

async function main() {
  await mkdir(REPORT_DIR, { recursive: true });

  const run = LIVE_MODE ? await runLiveChecks() : runPassiveCheck();

  let history: WatchdogRun[] = [];
  try {
    history = parseHistory(await readFile(HISTORY_PATH, "utf8"));
  } catch {
    history = [];
  }

  history.push(run);

  // Keep 14 days of history to avoid unbounded growth.
  const keepAfter = Date.now() - 14 * 24 * 60 * 60 * 1000;
  history = history.filter((entry) => new Date(entry.timestamp).getTime() >= keepAfter);

  const rolling = computeRolling(history, WINDOW_HOURS);
  const overall = overallFromChecks(run.checks);

  const summary: WatchdogSummary = {
    generatedAt: nowIso(),
    mode: run.mode,
    overall,
    rollingWindowHours: WINDOW_HOURS,
    rollingSmallFile: rolling,
    latestRun: run,
  };

  const jsonl = `${history.map((entry) => JSON.stringify(entry)).join("\n")}\n`;
  await writeFile(HISTORY_PATH, jsonl, "utf8");
  await writeFile(LATEST_JSON_PATH, `${JSON.stringify(summary, null, 2)}\n`, "utf8");
  await writeFile(LATEST_MD_PATH, `${renderMarkdown(summary)}\n`, "utf8");

  const backlog = await readFile(BACKLOG_PATH, "utf8");
  const updatedBacklog = updateBacklog(backlog, summary);
  if (updatedBacklog !== backlog) {
    await writeFile(BACKLOG_PATH, updatedBacklog, "utf8");
  }

  console.log(`Upload watchdog report written to ${LATEST_MD_PATH}`);
  if (summary.rollingSmallFile.alert) {
    console.error("ALERT: Upload small-file success rate is below 100% in rolling window.");
    process.exitCode = 1;
  } else if (summary.overall === "FAIL") {
    process.exitCode = 1;
  }
}

main().catch((error) => {
  console.error(error instanceof Error ? `${error.name}: ${error.message}` : String(error));
  process.exit(1);
});
