"""
Paper Trading Session Runner

Runs one complete paper-trading cycle:
  SCOUT → ORACLE → SENTINEL → APEX (paper)

Designed to run autonomously every morning pre-market.
All trades simulated. No real orders placed.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Bootstrap paths
_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT.parent / "trading"))

from shared.config import PAPER_LOG, SIGNAL_LOG, SENTINEL_LOG, PAPER_TRADING
from scout.agent import ScoutAgent
from oracle.agent import OracleAgent
from sentinel.agent import SentinelAgent
from apex.agent import ApexAgent


def run_session(min_premium: float = 100_000, top_n: int = 10) -> dict:
    assert PAPER_TRADING, "PAPER_TRADING must be True for this runner"

    session_id = f"SESSION-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"
    print(f"\n{'═'*65}")
    print(f"  📄 PAPER TRADING SESSION: {session_id}")
    print(f"{'═'*65}\n")

    results = {
        "session_id": session_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "signals": [],
        "analysis": [],
        "approved": [],
        "executed": [],
        "rejected": [],
    }

    # ── Step 1: SCOUT ─────────────────────────────────────────────
    print("[ 1/4 ] SCOUT: scanning unusual flow …")
    scout = ScoutAgent()
    signals = scout.run_sweep(min_premium=min_premium, top_n=top_n)
    results["signals"] = [{k: v for k, v in s.items() if k != "raw"} for s in signals]
    print(f"        → {len(signals)} signals above conviction threshold\n")

    if not signals:
        print("[ DONE ] No signals today. Session complete.")
        return results

    # ── Step 2: ORACLE ────────────────────────────────────────────
    print("[ 2/4 ] ORACLE: quantitative analysis …")
    oracle = OracleAgent()
    reports = oracle.batch_analyze(signals)
    results["analysis"] = [r.to_dict() for r in reports]
    print(f"        → {len(reports)} reports generated\n")

    # ── Step 3: SENTINEL ──────────────────────────────────────────
    print("[ 3/4 ] SENTINEL: pre-trade review …")
    sentinel = SentinelAgent(open_positions=0, daily_loss_so_far=0.0)
    tickets = []
    for r in reports:
        if not r.approved_for_review:
            print(f"        → SKIPPED {r.ticker} (below ORACLE gate)")
            results["rejected"].append({"ticker": r.ticker, "reason": "below_oracle_gate"})
            continue
        ticket = sentinel.review(r)
        tickets.append(ticket)
        if ticket.approved:
            results["approved"].append(ticket.to_dict())
        else:
            results["rejected"].append({
                "ticker": r.ticker,
                "ticket_id": ticket.ticket_id,
                "reasons": ticket.rejection_reasons,
            })
    print(f"        → {len(results['approved'])} approved, {len(results['rejected'])} rejected\n")

    # ── Step 4: APEX (paper execution) ────────────────────────────
    print("[ 4/4 ] APEX: paper execution …")
    apex = ApexAgent()
    for ticket_dict in results["approved"]:
        # Re-hydrate ticket object
        from sentinel.agent import TradeTicket
        t = TradeTicket(**{k: v for k, v in ticket_dict.items()
                           if k in TradeTicket.__dataclass_fields__})
        execution = apex.execute(t)
        if execution:
            results["executed"].append(execution)

    print(f"\n{'─'*65}")
    print(f"  SESSION SUMMARY: {session_id}")
    print(f"  Signals:  {len(results['signals'])}")
    print(f"  Approved: {len(results['approved'])}")
    print(f"  Executed: {len(results['executed'])} (paper)")
    print(f"  Rejected: {len(results['rejected'])}")
    print(f"{'─'*65}\n")

    # Write session summary
    summary_path = Path(__file__).parent / f"{session_id}.json"
    with open(summary_path, "w") as f:
        json.dump(results, f, indent=2, default=str)
    print(f"Session summary saved: {summary_path}")

    return results


if __name__ == "__main__":
    run_session()
