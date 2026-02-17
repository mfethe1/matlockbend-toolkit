#!/usr/bin/env python3
"""Trading Team Dashboard - Serves agent status over Tailscale"""
import http.server
import json
import os
import glob
from datetime import datetime
from pathlib import Path

PORT = 8088
STATUS_DIR = "/Volumes/Edrive/Projects/agent-coordination/status"
BACKLOG = "/Volumes/Edrive/Projects/agent-coordination/BACKLOG.md"

def get_agent_statuses():
    agents = {}
    for f in glob.glob(f"{STATUS_DIR}/*.json"):
        name = Path(f).stem
        try:
            with open(f) as fh:
                data = json.load(fh)
                data["_file"] = name
                data["_mtime"] = datetime.fromtimestamp(os.path.getmtime(f)).isoformat()
                agents[name] = data
        except Exception as e:
            agents[name] = {"error": str(e), "_file": name}
    return agents

def get_backlog_summary():
    try:
        with open(BACKLOG) as f:
            content = f.read()
        lines = [l.strip() for l in content.split('\n') if l.strip().startswith('- [')]
        open_tasks = [l for l in lines if '[ ]' in l]
        done_tasks = [l for l in lines if '[x]' in l or '[X]' in l]
        return {"open": len(open_tasks), "done": len(done_tasks), "tasks": open_tasks[:10]}
    except:
        return {"open": 0, "done": 0, "tasks": []}

def build_html():
    agents = get_agent_statuses()
    backlog = get_backlog_summary()
    
    agent_cards = ""
    for name, data in sorted(agents.items()):
        status = data.get("status", data.get("overall", "unknown"))
        if isinstance(status, dict):
            status = status.get("overall", "unknown")
        
        status_color = {"green": "#22c55e", "GREEN": "#22c55e", "operational": "#22c55e",
                        "degraded": "#f59e0b", "red": "#ef4444"}.get(status, "#6b7280")
        
        agent_name = data.get("agent", name)
        current_task = data.get("current_task", data.get("lastAction", "—"))
        updated = data.get("last_updated", data.get("updated_at", data.get("timestamp", data.get("_mtime", "?"))))
        blockers = data.get("blockers", [])
        blocker_text = f'<div class="blockers">⚠️ {len(blockers)} blocker(s)</div>' if blockers and len(blockers) > 0 else ''
        
        # Trading status special handling
        if name == "trading_status":
            services = data.get("status", {})
            if isinstance(services, dict):
                svc_html = ""
                for svc, info in services.items():
                    if svc == "overall": continue
                    if isinstance(info, dict):
                        ok = info.get("ok", False)
                        svc_html += f'<div class="svc {"svc-ok" if ok else "svc-fail"}">{svc}: {"✅" if ok else "❌"}</div>'
                blocker_text = f'<div class="services">{svc_html}</div>'
        
        agent_cards += f'''
        <div class="card">
            <div class="card-header">
                <span class="status-dot" style="background:{status_color}"></span>
                <span class="agent-name">{agent_name}</span>
                <span class="status-label">{status}</span>
            </div>
            <div class="task">{current_task}</div>
            {blocker_text}
            <div class="updated">Updated: {updated}</div>
        </div>'''
    
    backlog_html = ""
    for task in backlog["tasks"]:
        backlog_html += f'<div class="task-item">{task}</div>'
    
    return f'''<!DOCTYPE html>
<html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>🧠 Trading Team Dashboard</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ background:#0f172a; color:#e2e8f0; font-family:system-ui,-apple-system,sans-serif; padding:20px; }}
h1 {{ text-align:center; margin-bottom:8px; font-size:1.8rem; }}
.subtitle {{ text-align:center; color:#94a3b8; margin-bottom:24px; font-size:0.9rem; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; max-width:1400px; margin:0 auto; }}
.card {{ background:#1e293b; border-radius:12px; padding:20px; border:1px solid #334155; }}
.card-header {{ display:flex; align-items:center; gap:10px; margin-bottom:12px; }}
.status-dot {{ width:12px; height:12px; border-radius:50%; flex-shrink:0; }}
.agent-name {{ font-weight:700; font-size:1.1rem; }}
.status-label {{ margin-left:auto; font-size:0.8rem; text-transform:uppercase; color:#94a3b8; }}
.task {{ color:#cbd5e1; font-size:0.9rem; margin-bottom:8px; line-height:1.4; }}
.blockers {{ color:#f59e0b; font-size:0.85rem; margin-bottom:8px; }}
.services {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; }}
.svc {{ font-size:0.8rem; padding:2px 8px; border-radius:4px; }}
.svc-ok {{ background:#166534; }} .svc-fail {{ background:#991b1b; }}
.updated {{ color:#64748b; font-size:0.75rem; }}
.backlog {{ background:#1e293b; border-radius:12px; padding:20px; border:1px solid #334155; max-width:1400px; margin:24px auto 0; }}
.backlog h2 {{ margin-bottom:12px; font-size:1.2rem; }}
.backlog-stats {{ color:#94a3b8; margin-bottom:12px; font-size:0.9rem; }}
.task-item {{ color:#cbd5e1; font-size:0.85rem; padding:4px 0; border-bottom:1px solid #334155; }}
</style>
</head><body>
<h1>🧠 Trading Team Dashboard</h1>
<div class="subtitle">Auto-refreshes every 30s · {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} ET</div>
<div class="grid">{agent_cards}</div>
<div class="backlog">
    <h2>📋 Backlog ({backlog["open"]} open / {backlog["done"]} done)</h2>
    {backlog_html or '<div class="task-item">No open tasks</div>'}
</div>
</body></html>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(get_agent_statuses(), default=str).encode())
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(build_html().encode())
    
    def log_message(self, format, *args):
        pass  # Suppress request logging


if __name__ == "__main__":
    # Bind to Tailscale IP so it's accessible from the network
    server = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Dashboard running at http://100.76.63.58:{PORT}")
    server.serve_forever()
