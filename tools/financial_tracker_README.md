# Financial Tracker

## Files
- `tools/financial_tracker.py`
- DB: `artifacts/financial_tracker/finance.db`

## Features
1. **Import pipeline**
- Accepts CSV and Excel exports (`.csv`, `.xlsx`, `.xls`)
- Auto-detects file type:
  - `transactions`
  - `chart_of_accounts`
  - `invoices`
- Imports into SQLite with dedicated schema
- Reporting from transactions:
  - P&L
  - Balance Sheet

2. **Natural language queries**
- Examples supported:
  - "What was revenue last quarter?"
  - "Show open invoices"
  - "What are my biggest expenses this month?"
- Period reports:
  - `ytd`
  - `last_year`
  - custom start/end for P&L

3. **Confidentiality controls**
- `digest` output is directional only (no dollar amounts)
- `safe-share` enforces channel context rules:
  - `private` or `financials_channel`: full output
  - `group`: redacts dollar amounts
- Currency redaction helper catches dollar amounts

## CLI
```bash
python3 tools/financial_tracker.py import --file /path/transactions.csv
python3 tools/financial_tracker.py import --file /path/invoices.xlsx

python3 tools/financial_tracker.py report --type pnl --period ytd
python3 tools/financial_tracker.py report --type pnl --start 2026-01-01 --end 2026-03-31
python3 tools/financial_tracker.py report --type balance_sheet --as-of 2026-12-31

python3 tools/financial_tracker.py query --q "What was revenue last quarter?"
python3 tools/financial_tracker.py query --q "Show open invoices"
python3 tools/financial_tracker.py query --q "What are my biggest expenses this month?"

python3 tools/financial_tracker.py digest
python3 tools/financial_tracker.py safe-share --context group --json '{"answer":"Revenue was $12000"}'
```

## Reminder cadence
Use OpenClaw cron for recurring export reminders (example: weekdays at 9:00 local).
