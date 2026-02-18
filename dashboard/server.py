#!/usr/bin/env python3
"""Trading Team Dashboard - Serves agent status and cross-gateway status over Tailscale."""

from __future__ import annotations

import glob
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from urllib import error as urllib_error
from urllib import request as urllib_request
import http.server

PORT = 8088
STATUS_DIR = "/Volumes/Edrive/Projects/agent-coordination/status"
BACKLOG = "/Volumes/Edrive/Projects/agent-coordination/BACKLOG.md"
GATEWAY_REGISTRY = "/Volumes/Edrive/Projects/agent-coordination/standards/multi-gateway-monitoring.json"


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_tailscale_binding_url() -> str:
    default_ip = "0.0.0.0"
    return os.getenv("DASHBOARD_BIND_IP", default_ip)


def _read_json(path: str, fallback):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return fallback
    except Exception:
        return fallback


def get_agent_statuses() -> Dict[str, Any]:
    agents: Dict[str, Any] = {}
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


def get_backlog_summary() -> Dict[str, Any]:
    try:
        with open(BACKLOG) as f:
            content = f.read()
        lines = [l.strip() for l in content.split("\n") if l.strip().startswith("-")]
        open_tasks = [l for l in lines if "[ ]" in l]
        done_tasks = [l for l in lines if "[x]" in l or "[X]" in l]
        return {"open": len(open_tasks), "done": len(done_tasks), "tasks": open_tasks[:10]}
    except Exception:
        return {"open": 0, "done": 0, "tasks": []}


def _evaluate_gateway_payload(payload: Any) -> str:
    status = "unknown"
    if not isinstance(payload, dict):
        return status
    if isinstance(payload.get("status"), str):
        status = payload.get("status", status)
    elif isinstance(payload.get("agent"), dict) and isinstance(payload["agent"].get("status"), str):
        status = payload["agent"].get("status", status)
    return status.lower()


def _normalize_status_color(state: str) -> str:
    return {
        "green": "#22c55e",
        "operational": "#22c55e",
        "yellow": "#f59e0b",
        "degraded": "#f59e0b",
        "orange": "#f59e0b",
        "red": "#ef4444",
        "down": "#ef4444",
        "error": "#ef4444",
    }.get(state, "#6b7280")


def get_gateway_statuses() -> List[Dict[str, Any]]:
    cfg = _read_json(GATEWAY_REGISTRY, {
        "gateways": [
            {
                "name": "Lenny-Linux (local)",
                "url": "http://100.76.63.58:8088",
                "statusPath": "/api/status",
                "timeoutMs": 1500,
                "notes": "Fallback entry: override with your live gateway hostnames/IPs",
            }
        ]
    })

    entries = cfg.get("gateways", [])
    results: List[Dict[str, Any]] = []

    for g in entries:
        name = g.get("name", "Unknown Gateway")
        base_url = g.get("url", "")
        status_path = g.get("statusPath", "/")
        timeout_ms = int(g.get("timeoutMs", 1500))
        expect_text = g.get("expect", "")

        record: Dict[str, Any] = {
            "name": name,
            "url": base_url,
            "statusPath": status_path,
            "notes": g.get("notes", ""),
            "checked_at": _now_iso(),
        }

        if not base_url:
            record.update({"state": "unknown", "ok": False, "status": "not_configured", "error": "No URL configured"})
            results.append(record)
            continue

        endpoint = base_url.rstrip("/") + status_path
        req = urllib_request.Request(endpoint)
        req.add_header("Accept", "application/json")
        try:
            with urllib_request.urlopen(req, timeout=max(0.5, timeout_ms / 1000)) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                status_code = getattr(resp, "status", 0)
                state = "operational" if str(status_code).startswith("2") else "error"
                payload = None
                try:
                    payload = json.loads(body)
                    if isinstance(payload, dict):
                        eval_state = _evaluate_gateway_payload(payload)
                        if eval_state:
                            state = eval_state
                except Exception:
                    if expect_text and expect_text not in body:
                        state = "degraded"

                record.update({
                    "ok": str(status_code).startswith("2") and state not in ("error", "down"),
                    "status_code": status_code,
                    "state": state,
                    "status": f"HTTP {status_code}",
                    "payload_sample": (payload if isinstance(payload, dict) else None) if len(body) < 5000 else body[:5000],
                })
        except urllib_error.HTTPError as e:
            record.update({"ok": False, "status_code": e.code, "status": f"HTTP {e.code}", "state": "down", "error": str(e)})
        except Exception as e:
            record.update({"ok": False, "status": "unreachable", "state": "error", "error": str(e)})

        results.append(record)

    return results


def get_memu_gate_snapshot() -> Dict[str, Any]:
    agents = get_agent_statuses()
    snapshot: Dict[str, Any] = {"agents_with_gate": 0, "agents_total": len(agents), "details": []}
    passed = 0
    for name, data in agents.items():
        gate = data.get("memu_gate_check") if isinstance(data, dict) else None
        if not isinstance(gate, dict):
            continue
        snapshot["agents_with_gate"] += 1
        store_status = gate.get("store_status_code")
        search_status = gate.get("search_status_code")
        ok = (store_status == 200 and search_status == 200)
        if ok:
            passed += 1
        snapshot["details"].append({
            "agent": name,
            "ok": ok,
            "store_status": store_status,
            "search_status": search_status,
            "request_ids": gate.get("request_ids", []),
            "last_outcome": gate.get("require_last_outcome") or gate.get("last_outcome"),
        })
    snapshot["passed"] = passed
    return snapshot


def build_html() -> str:
    agents = get_agent_statuses()
    backlog = get_backlog_summary()
    gateways = get_gateway_statuses()
    memu_snapshot = get_memu_gate_snapshot()

    gateway_cards = ""
    for gw in sorted(gateways, key=lambda x: x.get("name", "")):
        color = _normalize_status_color(str(gw.get("state", "unknown").lower()))
        ok_text = "✅ Healthy" if gw.get("ok") else "⚠️ Issue"
        status_text = gw.get("status", "unknown")
        gateway_cards += f"""
        <div class="card">
            <div class="card-header">
                <span class="status-dot" style="background:{color}"></span>
                <span class="agent-name">🌐 {gw.get('name')}</span>
                <span class="status-label">{gw.get('state')}</span>
            </div>
            <div class="task">{ok_text} · {status_text}</div>
            <div class="blockers">{gw.get('url')}</div>
            <div class="updated">{gw.get('notes', '')}</div>
            <div class="updated">Updated: {gw.get('checked_at')}</div>
        </div>"""

    agent_cards = ""
    for name, data in sorted(agents.items()):
        status = data.get("status", data.get("overall", "unknown"))
        if isinstance(status, dict):
            status = status.get("overall", "unknown")

        status_color = _normalize_status_color(str(status).lower())
        agent_name = data.get("agent", name)
        current_task = data.get("current_task", data.get("lastAction", data.get("task", "—")))
        updated = data.get("last_updated", data.get("updated_at", data.get("timestamp", data.get("_mtime", "?"))))
        blockers = data.get("blockers", [])
        blocker_text = (
            f'<div class="blockers">⚠️ {len(blockers)} blocker(s)</div>'
            if blockers and len(blockers) > 0
            else ''
        )

        memu_ok = ""
        gate = data.get("memu_gate_check") if isinstance(data, dict) else None
        if isinstance(gate, dict):
            store_code = gate.get("store_status_code")
            search_code = gate.get("search_status_code")
            memu_ok = (
                f"<div class='blockers'>memU: store={store_code or 'na'} · search={search_code or 'na'}</div>"
            )

        if name == "trading_status":
            services = data.get("status", {})
            if isinstance(services, dict):
                svc_html = ""
                for svc, info in services.items():
                    if svc == "overall":
                        continue
                    if isinstance(info, dict):
                        ok = info.get("ok", False)
                        svc_html += (
                            f'<div class="svc {"svc-ok" if ok else "svc-fail"}">'
                            f"{svc}: {'✅' if ok else '❌'}</div>"
                        )
                blocker_text = f'<div class="services">{svc_html}</div>'

        agent_cards += f"""
        <div class="card">
            <div class="card-header">
                <span class="status-dot" style="background:{status_color}"></span>
                <span class="agent-name">{agent_name}</span>
                <span class="status-label">{status}</span>
            </div>
            <div class="task">{current_task}</div>
            {blocker_text}
            {memu_ok}
            <div class="updated">Updated: {updated}</div>
        </div>"""

    memu_cards = ""
    for detail in memu_snapshot.get("details", []):
        icon = "✅" if detail.get("ok") else "❌"
        status_line = (
            f"store={detail.get('store_status', 'n/a')}"
            f" search={detail.get('search_status', 'n/a')}"
            f" request_ids={detail.get('request_ids', [])}"
        )
        memu_cards += f"""
        <div class="card">
            <div class="card-header">
                <span class="status-dot" style="background:{"#22c55e" if detail.get('ok') else "#ef4444"}"></span>
                <span class="agent-name">MemU · {detail.get('agent')}</span>
                <span class="status-label">{"pass" if detail.get('ok') else "block"}</span>
            </div>
            <div class="task">{icon} {status_line}</div>
            <div class="updated">{detail.get('last_outcome', '')}</div>
        </div>"""

    backlog_html = "".join(f"<div class=\"task-item\">{task}</div>" for task in backlog["tasks"])

    return f'''<!DOCTYPE html>
<html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="30">
<title>🧠 Multi-Gateway Agent Dashboard</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ background:#0f172a; color:#e2e8f0; font-family:system-ui,-apple-system,sans-serif; padding:20px; }}
h1 {{ text-align:center; margin-bottom:8px; font-size:1.8rem; }}
.subtitle {{ text-align:center; color:#94a3b8; margin-bottom:24px; font-size:0.9rem; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; max-width:1400px; margin:0 auto; }}
.card {{ background:#1e293b; border-radius:12px; padding:20px; border:1px solid #334155; }}
.card-header {{ display:flex; align-items:center; gap:10px; margin-bottom:12px; }}
.status-dot {{ width:12px; height:12px; border-radius:50%; flex-shrink:0; }}
.agent-name {{ font-weight:700; font-size:1.05rem; }}
.status-label {{ margin-left:auto; font-size:0.8rem; text-transform:uppercase; color:#94a3b8; }}
.task {{ color:#cbd5e1; font-size:0.9rem; margin-bottom:8px; line-height:1.4; }}
.blockers {{ color:#f59e0b; font-size:0.85rem; margin-bottom:8px; }}
.services {{ display:flex; flex-wrap:wrap; gap:6px; margin-bottom:8px; }}
.svc {{ font-size:0.8rem; padding:2px 8px; border-radius:4px; }}
.svc-ok {{ background:#166534; }} .svc-fail {{ background:#991b1b; }}
.updated {{ color:#64748b; font-size:0.75rem; }}
section {{ max-width:1400px; margin:24px auto 0; }}
section h2 {{ margin-bottom:12px; font-size:1.2rem; }}
.backlog {{ background:#1e293b; border-radius:12px; padding:20px; border:1px solid #334155; }}
.section-row {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; max-width:1400px; margin:24px auto 0; }}
.section-row .section-card {{ background:#1e293b; border-radius:12px; padding:16px; border:1px solid #334155; }}
.backlog-stats {{ color:#94a3b8; margin-bottom:12px; font-size:0.9rem; }}
.task-item {{ color:#cbd5e1; font-size:0.85rem; padding:4px 0; border-bottom:1px solid #334155; }}
</style>
</head><body>
<h1>🧠 Multi-Gateway Agent Dashboard</h1>
<div class="subtitle">Auto-refreshes every 30s · {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} ET</div>
<div class="grid">{agent_cards}</div>
<section>
    <h2>📡 Cross-Gateway Health</h2>
    <div class="grid">{gateway_cards}</div>
</section>
<section class="section-row">
    <div class="section-card">
        <h2>🧠 MemU Compliance Snapshot</h2>
        <div class="backlog-stats">{memu_snapshot.get('passed',0)} / {memu_snapshot.get('agents_with_gate',0)} lanes passing</div>
        <div class="grid">{memu_cards}</div>
    </div>
    <div class="section-card backlog">
        <h2>📋 Backlog ({backlog['open']} open / {backlog['done']} done)</h2>
        {backlog_html or '<div class="task-item">No open tasks</div>'}
    </div>
</section>
</body></html>'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/api/status":
            payload = {"agents": get_agent_statuses(), "gateway_status": get_gateway_statuses(), "memu_gate": get_memu_gate_snapshot()}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(payload, default=str).encode())
        elif self.path == "/api/cluster":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            data = {
                "agents": get_agent_statuses(),
                "gateways": get_gateway_statuses(),
                "backlog": get_backlog_summary(),
                "memu_gate": get_memu_gate_snapshot(),
                "checked_at": _now_iso(),
            }
            self.wfile.write(json.dumps(data, default=str).encode())
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(build_html().encode())

    def log_message(self, format, *args):
        pass  # Suppress request logging


if __name__ == "__main__":
    bind_ip = get_tailscale_binding_url()
    # Bind to all interfaces so it's accessible across Tailscale
    server = http.server.HTTPServer((bind_ip, PORT), Handler)
    print(f"Dashboard running at http://{bind_ip}:{PORT}")
    print(f"Read-only data from {STATUS_DIR}")
    print(f"Gateway registry: {GATEWAY_REGISTRY}")
    server.serve_forever()
