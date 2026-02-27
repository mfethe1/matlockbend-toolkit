#!/usr/bin/env python3
"""
Build an A+ setup table from precomputed signal inputs.

Input: JSON list of setups with fields:
- symbol
- orb_confirmed (bool)
- expected_move_ok (bool)
- gamma_flow_confirmed (bool)
- regime_ok (bool)
- entry
- stop
- take_profit

Output: Markdown table + pass/fail tag.
"""
import json
import sys
from pathlib import Path


def score(row: dict) -> tuple[int, str]:
    checks = [
        bool(row.get("orb_confirmed")),
        bool(row.get("expected_move_ok")),
        bool(row.get("gamma_flow_confirmed")),
        bool(row.get("regime_ok")),
    ]
    s = sum(1 for c in checks if c)
    label = "PASS" if s >= 4 else ("WATCH" if s >= 3 else "FAIL")
    return s, label


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: build_a_plus_setup_table.py <input.json> [output.md]")
        return 1

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("trading/a_plus_setups.md")

    rows = json.loads(input_path.read_text())
    lines = []
    lines.append("# A+ Setup Table")
    lines.append("")
    lines.append("| Symbol | ORB | ExpMove | Gamma/Flow | Regime | Score | Verdict | Entry | TP | SL |")
    lines.append("|---|---|---|---|---|---:|---|---|---|---|")

    for r in rows:
        s, v = score(r)
        lines.append(
            f"| {r.get('symbol','?')} | {'✅' if r.get('orb_confirmed') else '❌'} | {'✅' if r.get('expected_move_ok') else '❌'} | {'✅' if r.get('gamma_flow_confirmed') else '❌'} | {'✅' if r.get('regime_ok') else '❌'} | {s}/4 | **{v}** | {r.get('entry','-')} | {r.get('take_profit','-')} | {r.get('stop','-')} |"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n")
    print(f"Wrote {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
