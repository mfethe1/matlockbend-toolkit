import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { exec } from "node:child_process";
import { promisify } from "node:util";

const execAsync = promisify(exec);

type CheckStatus = "PASS" | "FAIL" | "N/A";

type CheckResult = {
  name: string;
  status: CheckStatus;
  details: string;
  command?: string;
  durationMs?: number;
  outputSnippet?: string;
};

const ROOT = path.resolve(__dirname, "..");
const REPORT_PATH = path.join(ROOT, "reports", "launch-readiness", "latest.md");
const UPLOAD_WATCHDOG_SUMMARY_PATH = path.join(ROOT, "reports", "upload-watchdog", "latest.json");
const REVIEW_THRESHOLD = Number(process.env.LAUNCH_REVIEW_SCORE_THRESHOLD ?? "80");

function tail(text: string, max = 1200): string {
  if (!text) return "";
  const trimmed = text.trim();
  return trimmed.length <= max ? trimmed : `...${trimmed.slice(-max)}`;
}

async function runCommand(name: string, command: string): Promise<CheckResult> {
  const start = Date.now();
  try {
    const { stdout, stderr } = await execAsync(command, {
      cwd: ROOT,
      env: process.env,
      maxBuffer: 1024 * 1024 * 20,
    });

    return {
      name,
      status: "PASS",
      details: "Completed successfully.",
      command,
      durationMs: Date.now() - start,
      outputSnippet: tail([stdout, stderr].filter(Boolean).join("\n")),
    };
  } catch (error: any) {
    return {
      name,
      status: "FAIL",
      details: error?.message || "Command failed.",
      command,
      durationMs: Date.now() - start,
      outputSnippet: tail([error?.stdout, error?.stderr].filter(Boolean).join("\n")),
    };
  }
}

async function reviewCouncilCheck(): Promise<CheckResult> {
  const reviewsDir = path.join(ROOT, "reviews");
  const scorePattern = /(?:overall|council|launch)?\s*score\s*[:=-]\s*(\d+(?:\.\d+)?)/gi;

  let files: string[] = [];
  try {
    files = (await readdir(reviewsDir)).filter((f) => f.endsWith(".md") || f.endsWith(".json"));
  } catch {
    return {
      name: "Review council score threshold",
      status: "N/A",
      details: "No reviews directory found.",
    };
  }

  const foundScores: Array<{ file: string; score: number }> = [];

  for (const file of files) {
    const fullPath = path.join(reviewsDir, file);
    const content = await readFile(fullPath, "utf8");
    let match: RegExpExecArray | null;
    while ((match = scorePattern.exec(content))) {
      foundScores.push({ file, score: Number(match[1]) });
    }
  }

  if (!foundScores.length) {
    return {
      name: "Review council score threshold",
      status: "N/A",
      details: `No parsable score entries found in ${reviewsDir}.`,
    };
  }

  const minScore = Math.min(...foundScores.map((s) => s.score));
  const passing = minScore >= REVIEW_THRESHOLD;
  const sampled = foundScores.slice(0, 10).map((s) => `${s.file}: ${s.score}`).join(", ");

  return {
    name: "Review council score threshold",
    status: passing ? "PASS" : "FAIL",
    details: `${passing ? "All" : "One or more"} review scores ${passing ? "meet" : "are below"} threshold ${REVIEW_THRESHOLD}. Min score: ${minScore}.`,
    outputSnippet: `Scores found (${foundScores.length}): ${sampled}${foundScores.length > 10 ? ", ..." : ""}`,
  };
}

async function uploadWatchdogCheck(): Promise<CheckResult> {
  try {
    const raw = await readFile(UPLOAD_WATCHDOG_SUMMARY_PATH, "utf8");
    const parsed = JSON.parse(raw) as {
      mode?: string;
      overall?: string;
      rollingSmallFile?: { successRate?: number | null; passes?: number; attempts?: number; alert?: boolean };
    };

    const rolling = parsed.rollingSmallFile ?? {};
    const successRate = rolling.successRate;
    const alert = Boolean(rolling.alert) || (typeof successRate === "number" && successRate < 100);

    if ((parsed.mode ?? "").toLowerCase() === "passive") {
      return {
        name: "Upload watchdog (hourly regression)",
        status: "N/A",
        details: "Watchdog in passive mode. Set UPLOAD_WATCHDOG_LIVE=1 for live hourly upload checks.",
        outputSnippet: `Summary source: ${UPLOAD_WATCHDOG_SUMMARY_PATH}`,
      };
    }

    return {
      name: "Upload watchdog (hourly regression)",
      status: alert ? "FAIL" : "PASS",
      details: alert
        ? `Small-file upload success rate dropped below 100% (${successRate ?? "n/a"}% | ${rolling.passes ?? 0}/${rolling.attempts ?? 0}).`
        : `Small-file upload success rate is 100% (${rolling.passes ?? 0}/${rolling.attempts ?? 0}).`,
      outputSnippet: `Summary source: ${UPLOAD_WATCHDOG_SUMMARY_PATH}`,
    };
  } catch {
    return {
      name: "Upload watchdog (hourly regression)",
      status: "N/A",
      details: "No watchdog summary found yet. Run `npm run watchdog:upload` to seed report data.",
      outputSnippet: `Expected summary path: ${UPLOAD_WATCHDOG_SUMMARY_PATH}`,
    };
  }
}

function overallStatus(checks: CheckResult[]): "PASS" | "FAIL" {
  return checks.some((c) => c.status === "FAIL") ? "FAIL" : "PASS";
}

function renderReport(checks: CheckResult[]): string {
  const now = new Date().toISOString();
  const overall = overallStatus(checks);

  const lines = [
    "# Launch Readiness Gate Report",
    "",
    `- **Timestamp (UTC):** ${now}`,
    `- **Overall:** **${overall}**`,
    "",
    "## Component Status",
    "",
    "| Component | Status | Details |",
    "|---|---|---|",
    ...checks.map((c) => `| ${c.name} | ${c.status} | ${c.details.replace(/\|/g, "\\|")} |`),
    "",
    "## Execution Evidence",
    "",
  ];

  for (const check of checks) {
    lines.push(`### ${check.name}`);
    lines.push(`- Status: **${check.status}**`);
    if (check.command) lines.push(`- Command: \`${check.command}\``);
    if (typeof check.durationMs === "number") lines.push(`- Duration: ${check.durationMs} ms`);
    if (check.outputSnippet) {
      lines.push("- Output (tail):");
      lines.push("```text");
      lines.push(check.outputSnippet);
      lines.push("```");
    }
    lines.push("");
  }

  return lines.join("\n");
}

async function main() {
  const checks: CheckResult[] = [];

  checks.push(await runCommand("Typecheck sanity", "npx tsc --noEmit"));
  checks.push(await runCommand("Build sanity", "npm run build"));

  checks.push(
    await runCommand(
      "Targeted security route checks (estimate/share/auth)",
      "E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/auth/callback-regression.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/02-auth-flow.spec.ts --reporter=line"
    )
  );

  checks.push(
    await runCommand(
      "Targeted E2E/UI smoke (route integrity + auth redirect + share flow + dashboard projects)",
      "E2E_BASE_URL=https://buildbid.app npx playwright test tests/e2e/ui/00-route-link-integrity.spec.ts tests/e2e/ui/02-auth-flow.spec.ts tests/e2e/ui/06-share-export.spec.ts tests/e2e/ui/03-dashboard-projects.spec.ts --reporter=line"
    )
  );

  checks.push(await runCommand("Upload watchdog refresh", "npm run watchdog:upload"));
  checks.push(await uploadWatchdogCheck());
  checks.push(await reviewCouncilCheck());

  const report = renderReport(checks);
  await mkdir(path.dirname(REPORT_PATH), { recursive: true });
  await writeFile(REPORT_PATH, report, "utf8");

  const overall = overallStatus(checks);
  console.log(report);

  if (overall === "FAIL") {
    process.exitCode = 1;
  }
}

main().catch(async (error) => {
  const message = error instanceof Error ? `${error.name}: ${error.message}` : String(error);
  await mkdir(path.dirname(REPORT_PATH), { recursive: true });
  await writeFile(
    REPORT_PATH,
    `# Launch Readiness Gate Report\n\n- **Timestamp (UTC):** ${new Date().toISOString()}\n- **Overall:** **FAIL**\n\nFatal error while running gate:\n\n\`\`\`text\n${message}\n\`\`\`\n`,
    "utf8"
  );
  console.error(message);
  process.exit(1);
});
