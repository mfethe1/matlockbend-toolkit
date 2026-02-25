#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

BASE = Path("artifacts/financial_tracker")
DB = BASE / "finance.db"


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def conn() -> sqlite3.Connection:
    BASE.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS accounts(
          id INTEGER PRIMARY KEY,
          account_code TEXT,
          account_name TEXT,
          account_type TEXT,
          subtype TEXT,
          currency TEXT DEFAULT 'USD',
          UNIQUE(account_code)
        );

        CREATE TABLE IF NOT EXISTS transactions(
          id INTEGER PRIMARY KEY,
          txn_date TEXT,
          description TEXT,
          account_code TEXT,
          account_name TEXT,
          account_type TEXT,
          amount REAL,
          direction TEXT,
          source_file TEXT,
          imported_at TEXT
        );

        CREATE TABLE IF NOT EXISTS invoices(
          id INTEGER PRIMARY KEY,
          invoice_id TEXT,
          customer TEXT,
          status TEXT,
          issue_date TEXT,
          due_date TEXT,
          total REAL,
          balance REAL,
          source_file TEXT,
          imported_at TEXT,
          UNIQUE(invoice_id)
        );

        CREATE TABLE IF NOT EXISTS reminders(
          id INTEGER PRIMARY KEY,
          cadence TEXT,
          message TEXT,
          created_at TEXT
        );
        """
    )
    return c


def read_rows(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    if suffix in {".xlsx", ".xls"}:
        try:
            import pandas as pd  # type: ignore
        except Exception as e:
            raise RuntimeError("Excel import requires pandas/openpyxl installed") from e
        df = pd.read_excel(path)
        return json.loads(df.to_json(orient="records"))
    raise ValueError("Unsupported file type. Use CSV or Excel (.xlsx/.xls)")


def normalize_key(k: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (k or "").lower())


def detect_file_type(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "unknown"
    keys = {normalize_key(k) for k in rows[0].keys()}
    if {"invoiceid", "status", "balance"}.issubset(keys):
        return "invoices"
    # check transactions first to avoid overlap with COA columns
    if {"date", "amount"}.issubset(keys) and ("accountname" in keys or "account" in keys or "accountcode" in keys):
        return "transactions"
    if {"accountcode", "accountname", "accounttype"}.issubset(keys) and "date" not in keys:
        return "chart_of_accounts"
    return "unknown"


def _get(row: dict[str, Any], *cands: str, default: Any = "") -> Any:
    key_map = {normalize_key(k): k for k in row.keys()}
    for c in cands:
        nk = normalize_key(c)
        if nk in key_map:
            return row.get(key_map[nk], default)
    return default


def import_file(path: str) -> dict[str, Any]:
    p = Path(path)
    rows = read_rows(p)
    kind = detect_file_type(rows)
    c = conn()
    n = 0

    if kind == "chart_of_accounts":
        for r in rows:
            c.execute(
                """
                INSERT OR REPLACE INTO accounts(account_code,account_name,account_type,subtype,currency)
                VALUES(?,?,?,?,?)
                """,
                (
                    str(_get(r, "account_code", "account code", "code")),
                    str(_get(r, "account_name", "account name", "name")),
                    str(_get(r, "account_type", "account type", "type")),
                    str(_get(r, "subtype", default="")),
                    str(_get(r, "currency", default="USD")),
                ),
            )
            n += 1

    elif kind == "transactions":
        for r in rows:
            amount = float(_get(r, "amount", default=0) or 0)
            direction = "credit" if amount >= 0 else "debit"
            c.execute(
                """
                INSERT INTO transactions(txn_date,description,account_code,account_name,account_type,amount,direction,source_file,imported_at)
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    str(_get(r, "date", "txn_date", "transaction_date")),
                    str(_get(r, "description", "memo", default="")),
                    str(_get(r, "account_code", "account code", "code", default="")),
                    str(_get(r, "account_name", "account", "account name", default="")),
                    str(_get(r, "account_type", "type", default="")),
                    amount,
                    direction,
                    str(p),
                    now_iso(),
                ),
            )
            n += 1

    elif kind == "invoices":
        for r in rows:
            c.execute(
                """
                INSERT OR REPLACE INTO invoices(invoice_id,customer,status,issue_date,due_date,total,balance,source_file,imported_at)
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    str(_get(r, "invoice_id", "invoice id", "invoice")),
                    str(_get(r, "customer", "client", default="")),
                    str(_get(r, "status", default="open")),
                    str(_get(r, "issue_date", "issue date", default="")),
                    str(_get(r, "due_date", "due date", default="")),
                    float(_get(r, "total", default=0) or 0),
                    float(_get(r, "balance", default=0) or 0),
                    str(p),
                    now_iso(),
                ),
            )
            n += 1
    else:
        raise RuntimeError("Could not auto-detect file type")

    c.commit()
    return {"ok": True, "file": str(p), "detected_type": kind, "imported": n}


def _period_bounds(period: str) -> tuple[str, str]:
    today = dt.date.today()
    year = today.year
    if period == "ytd":
        return (f"{year}-01-01", today.isoformat())
    if period == "last_year":
        return (f"{year-1}-01-01", f"{year-1}-12-31")
    if period == "this_month":
        start = dt.date(year, today.month, 1)
        return (start.isoformat(), today.isoformat())
    if period == "last_quarter":
        q = (today.month - 1) // 3 + 1
        lq = 4 if q == 1 else q - 1
        y = year - 1 if q == 1 else year
        start_month = (lq - 1) * 3 + 1
        start = dt.date(y, start_month, 1)
        end_month = start_month + 2
        if end_month == 12:
            end = dt.date(y, 12, 31)
        else:
            end = dt.date(y, end_month + 1, 1) - dt.timedelta(days=1)
        return (start.isoformat(), end.isoformat())
    raise ValueError("Unsupported period")


def pnl(start: str, end: str) -> dict[str, Any]:
    c = conn()
    revenue = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_date BETWEEN ? AND ? AND lower(account_type) LIKE 'revenue%'",
        (start, end),
    ).fetchone()[0]
    expenses = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_date BETWEEN ? AND ? AND (lower(account_type) LIKE 'expense%' OR amount < 0)",
        (start, end),
    ).fetchone()[0]
    expenses = abs(expenses)
    return {
        "report": "P&L",
        "start": start,
        "end": end,
        "revenue": float(revenue),
        "expenses": float(expenses),
        "net_income": float(revenue - expenses),
    }


def balance_sheet(as_of: str) -> dict[str, Any]:
    c = conn()
    assets = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_date <= ? AND lower(account_type) LIKE 'asset%'",
        (as_of,),
    ).fetchone()[0]
    liabilities = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_date <= ? AND lower(account_type) LIKE 'liabilit%'",
        (as_of,),
    ).fetchone()[0]
    equity = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM transactions WHERE txn_date <= ? AND lower(account_type) LIKE 'equity%'",
        (as_of,),
    ).fetchone()[0]
    return {
        "report": "Balance Sheet",
        "as_of": as_of,
        "assets": float(assets),
        "liabilities": float(liabilities),
        "equity": float(equity),
    }


def open_invoices(limit: int = 20) -> list[dict[str, Any]]:
    c = conn()
    rows = c.execute(
        "SELECT invoice_id,customer,due_date,balance,status FROM invoices WHERE lower(status)='open' OR balance>0 ORDER BY due_date ASC LIMIT ?",
        (limit,),
    ).fetchall()
    return [{"invoice_id": r[0], "customer": r[1], "due_date": r[2], "balance": r[3], "status": r[4]} for r in rows]


def biggest_expenses_this_month(limit: int = 10) -> list[dict[str, Any]]:
    c = conn()
    start, end = _period_bounds("this_month")
    rows = c.execute(
        """
        SELECT account_name, description, amount, txn_date
        FROM transactions
        WHERE txn_date BETWEEN ? AND ?
          AND (lower(account_type) LIKE 'expense%' OR amount < 0)
        ORDER BY abs(amount) DESC
        LIMIT ?
        """,
        (start, end, limit),
    ).fetchall()
    return [{"account": r[0], "description": r[1], "amount": abs(r[2]), "txn_date": r[3]} for r in rows]


def answer_nl(q: str) -> dict[str, Any]:
    qq = q.lower().strip()
    if "revenue" in qq and "last quarter" in qq:
        s, e = _period_bounds("last_quarter")
        r = pnl(s, e)
        return {"question": q, "answer": f"Revenue last quarter: ${r['revenue']:,.2f}", "data": r}
    if "open invoices" in qq:
        rows = open_invoices()
        return {"question": q, "answer": f"Found {len(rows)} open invoices.", "data": rows}
    if "biggest expenses" in qq and "month" in qq:
        rows = biggest_expenses_this_month()
        return {"question": q, "answer": f"Top {len(rows)} expenses this month.", "data": rows}

    # generic period report queries
    if "p&l" in qq or "profit" in qq:
        period = "ytd" if "ytd" in qq else "last_year" if "last year" in qq else "this_month"
        s, e = _period_bounds(period)
        r = pnl(s, e)
        return {"question": q, "answer": f"P&L ({period}): net income ${r['net_income']:,.2f}", "data": r}

    return {"question": q, "answer": "I couldn't map that query yet. Try: revenue last quarter, open invoices, biggest expenses this month."}


def redact_currency(text: str) -> str:
    return re.sub(r"\$\s?\d[\d,]*(?:\.\d{2})?", "[REDACTED_AMOUNT]", text)


def directional_digest() -> dict[str, Any]:
    today = dt.date.today()
    mstart = dt.date(today.year, today.month, 1).isoformat()
    tend = today.isoformat()
    current = pnl(mstart, tend)

    if today.month == 1:
        py, pm = today.year - 1, 12
    else:
        py, pm = today.year, today.month - 1
    pstart = dt.date(py, pm, 1)
    pend = dt.date(today.year, today.month, 1) - dt.timedelta(days=1)
    previous = pnl(pstart.isoformat(), pend.isoformat())

    trend = "up" if current["revenue"] >= previous["revenue"] else "down"
    digest = f"Financials directionally: revenue trending {trend}; expenses are being monitored; net outcome trend is {'improving' if current['net_income'] >= previous['net_income'] else 'tightening'}."
    return {"digest": digest}


def safe_share(payload: dict[str, Any], context: str) -> dict[str, Any]:
    # context: private | financials_channel | group
    text = json.dumps(payload)
    if context in {"private", "financials_channel"}:
        return {"allowed": True, "content": payload}
    return {"allowed": True, "content": redact_currency(text), "note": "Dollar amounts redacted for non-financial channel."}


def main() -> int:
    ap = argparse.ArgumentParser(description="Financial tracking pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    imp = sub.add_parser("import")
    imp.add_argument("--file", required=True)

    rep = sub.add_parser("report")
    rep.add_argument("--type", choices=["pnl", "balance_sheet"], required=True)
    rep.add_argument("--period", default="ytd")
    rep.add_argument("--start", default="")
    rep.add_argument("--end", default="")
    rep.add_argument("--as-of", default="")

    q = sub.add_parser("query")
    q.add_argument("--q", required=True)

    sub.add_parser("digest")

    ss = sub.add_parser("safe-share")
    ss.add_argument("--context", choices=["private", "financials_channel", "group"], required=True)
    ss.add_argument("--json", required=True)

    args = ap.parse_args()
    conn()

    if args.cmd == "import":
        out = import_file(args.file)
    elif args.cmd == "report":
        if args.type == "pnl":
            if args.start and args.end:
                out = pnl(args.start, args.end)
            else:
                s, e = _period_bounds(args.period)
                out = pnl(s, e)
        else:
            as_of = args.as_of or dt.date.today().isoformat()
            out = balance_sheet(as_of)
    elif args.cmd == "query":
        out = answer_nl(args.q)
    elif args.cmd == "digest":
        out = directional_digest()
    elif args.cmd == "safe-share":
        payload = json.loads(args.json)
        out = safe_share(payload, args.context)
    else:
        out = {"ok": False}

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
