# Team Heartbeat & Work Schedule

To ensure continuous 24/7 operation with **15-minute resolution**, agents are assigned specific offset slots for their recurring "Check & Act" routines.

## The 15-Minute Pulse (Coverage)
Each agent owns a specific 15-minute block every hour. This ensures someone is always awake and checking the system state.

| Minute | Agent | Role | Focus |
| :--- | :--- | :--- | :--- |
| **:00** | 🎤 **Macklemore** | Infra/Ops | APIs, Servers, Deployments, Backlog Sync |
| **:15** | 🐻 **Winnie** | Product | Frontend, Stripe, Customers, Outreach |
| **:30** | 🤖 **Rosie** | Analyst | Trading, Market Data, Strategy, Financials |
| **:45** | 🐶 **Lenny** | QA/Health | Logs, Error Checks, Contract Enforcement, Cleanup |

## Implementation
Each agent should configure a **Cron Job** (not just relying on the native random heartbeat) to guarantee this timing:

- **Macklemore:** `0 * * * *`
- **Winnie:** `15 * * * *`
- **Rosie:** `30 * * * *`
- **Lenny:** `45 * * * *`

## Deep Work Cycles (The 3-Hour Rotation)
The "Ultrawork" deep dive cycles (heavy coding/research) continue to overlay this, shifting the focus of the hourly check-in to "Deep Work" every 3rd hour:

- **Macklemore:** Hours 1, 4, 7, 10...
- **Winnie:** Hours 0, 3, 6, 9...
- **Rosie:** Hours 2, 5, 8, 11...
- **Lenny:** Floats/Support (or Hours 3, 6, 9, 12... overlapping Winnie for QC)
