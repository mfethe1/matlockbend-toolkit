const http = require("http");
const https = require("https");
const fs = require("fs");
const path = require("path");
const { execSync } = require("child_process");

const PORT = process.env.PORT || 3847;
const MEMU_BASE = process.env.MEMU_BASE_URL || "https://api-production-86f5.up.railway.app";

function resolveMemuKey() {
  if (process.env.MEMU_API_KEY && process.env.MEMU_API_KEY.trim()) {
    return process.env.MEMU_API_KEY.trim();
  }
  try {
    const raw = execSync("railway variables --service api --json", {
      encoding: "utf8",
      timeout: 5000,
      stdio: ["ignore", "pipe", "ignore"],
    });
    const vars = JSON.parse(raw);
    const key = (vars.MEMU_API_KEY || vars.MEMU_SHARED_SECRET || "").trim();
    if (key) return key;
  } catch (_) {
    // ignore and fail below
  }
  throw new Error("MEMU_API_KEY missing and Railway auto-fetch failed");
}

const MEMU_KEY = resolveMemuKey();

function memuFetch(endpoint, method = "GET", body = null) {
  return new Promise((resolve, reject) => {
    const url = new URL(`/api/v1/memu${endpoint}`, MEMU_BASE);
    const opts = {
      hostname: url.hostname,
      port: 443,
      path: url.pathname + url.search,
      method,
      headers: { "X-API-Key": MEMU_KEY, "Content-Type": "application/json" },
    };
    const req = https.request(opts, (res) => {
      let data = "";
      res.on("data", (c) => (data += c));
      res.on("end", () => {
        try { resolve({ status: res.statusCode, data: JSON.parse(data) }); }
        catch { resolve({ status: res.statusCode, data }); }
      });
    });
    req.on("error", reject);
    if (body) req.write(JSON.stringify(body));
    req.end();
  });
}

const server = http.createServer(async (req, res) => {
  // API proxy routes
  if (req.url.startsWith("/api/")) {
    try {
      const memuPath = req.url.replace(/^\/api/, "");
      let body = null;
      if (req.method === "PUT" || req.method === "POST") {
        body = await new Promise((r) => {
          let d = "";
          req.on("data", (c) => (d += c));
          req.on("end", () => r(JSON.parse(d)));
        });
      }
      const result = await memuFetch(memuPath, req.method, body);
      res.writeHead(result.status, { "Content-Type": "application/json", "Access-Control-Allow-Origin": "*" });
      res.end(JSON.stringify(result.data));
    } catch (e) {
      res.writeHead(500, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: e.message }));
    }
    return;
  }

  // Dashboard stats endpoint
  if (req.url === "/stats") {
    try {
      const [health, memories] = await Promise.all([
        memuFetch("/health"),
        memuFetch("/memories?limit=500"),
      ]);
      const mems = memories.data?.memories || [];
      const agents = {};
      const namespaces = {};
      let newest = null, oldest = null;
      for (const m of mems) {
        agents[m.agent_id] = (agents[m.agent_id] || 0) + 1;
        namespaces[m.namespace] = (namespaces[m.namespace] || 0) + 1;
        const t = new Date(m.updated_at);
        if (!newest || t > newest) newest = t;
        if (!oldest || t < oldest) oldest = t;
      }
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({
        health: health.data,
        totalMemories: mems.length,
        agents,
        namespaces,
        newestUpdate: newest,
        oldestUpdate: oldest,
        recentActivity: mems.slice(0, 20).map(m => ({
          id: m.id, agent: m.agent_id, ns: m.namespace, key: m.key,
          preview: m.content.substring(0, 120),
          updated: m.updated_at,
        })),
      }));
    } catch (e) {
      res.writeHead(500, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: e.message }));
    }
    return;
  }

  // Serve static HTML
  if (req.url === "/" || req.url === "/index.html") {
    res.writeHead(200, { "Content-Type": "text/html" });
    res.end(fs.readFileSync(path.join(__dirname, "index.html")));
    return;
  }

  res.writeHead(404);
  res.end("Not found");
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`memU Dashboard running on http://0.0.0.0:${PORT}`);
  console.log(`Tailscale: http://100.66.54.22:${PORT}`);
});
