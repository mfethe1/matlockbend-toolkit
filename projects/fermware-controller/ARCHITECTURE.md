# FermWare Controller - Architecture Design

## Why NOT Fork OpenClaw

OpenClaw is designed for **conversational AI agents** (chat, messaging, browser automation).
Fermentation control needs **real-time deterministic control loops**.

| Requirement | OpenClaw | What We Need |
|-------------|----------|--------------|
| Timing | Async/event-driven | Deterministic ms-level |
| Safety | None built-in | Fail-safe interlocks |
| Audit | Chat-focused | 21 CFR Part 11 |
| Data | Text/messages | Time-series process data |
| Control | None | PID loops, setpoints |

**Verdict:** Build a dedicated control service, use OpenClaw agents as advisors.

---

## Recommended Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    OPERATOR INTERFACE                        │
│  - Web dashboard (trends, alarms, approvals)                │
│  - Mobile alerts                                            │
│  - Audit trail viewer                                       │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              AI ADVISOR (OpenClaw Integration)               │
│                                                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ Trend       │  │ Anomaly     │  │ Setpoint            │  │
│  │ Analysis    │  │ Detection   │  │ Recommendation      │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
│                                                              │
│  Model: Kimi K2.5 (local) or Gemini 3 Flash (cloud)         │
│  Role: ADVISE ONLY - never direct control                   │
└─────────────────────────┬───────────────────────────────────┘
                          │ Recommendations (via API)
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              APPROVAL WORKFLOW ENGINE                        │
│                                                              │
│  - Electronic signatures (21 CFR Part 11)                   │
│  - Role-based approval chains                               │
│  - Time-boxed auto-approve for low-risk changes             │
│  - Rejection with reason logging                            │
└─────────────────────────┬───────────────────────────────────┘
                          │ Approved setpoints
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              FERMWARE CONTROL SERVICE                        │
│                          (VALIDATED)                         │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Process Controller                       │    │
│  │  - PID control loops (pH, DO, temp)                  │    │
│  │  - Feed rate calculations                            │    │
│  │  - Cascade control                                   │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Safety Manager                          │    │
│  │  - Hard limits (AI cannot bypass)                    │    │
│  │  - Interlock logic                                   │    │
│  │  - Emergency shutdown                                │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              Audit Logger                            │    │
│  │  - Every setpoint change                             │    │
│  │  - Who approved, when, why                           │    │
│  │  - Immutable, tamper-evident                         │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────┬───────────────────────────────────┘
                          │ OPC-UA
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              OPC-UA INTERFACE                                │
│                                                              │
│  - Read: pH, DO, temp, agitation, weight, etc.              │
│  - Write: Setpoints (with safety bounds check)              │
│  - Subscribe: Real-time data streaming                      │
│  - Buffered writes for network resilience                   │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              PLC / DCS / SCADA                               │
│                                                              │
│  - Rockwell, Siemens, ABB, Emerson, etc.                    │
│  - HARD safety limits in PLC (can't be bypassed by SW)      │
│  - Physical interlocks                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## Phase 1: OPC Synthetic Data Generator

Build a simulator that generates realistic fermentation data for testing.

### Data Model

```python
@dataclass
class FermentationState:
    timestamp: datetime
    
    # Process variables
    ph: float              # 6.0 - 8.0 typical
    dissolved_oxygen: float # 20-80% saturation
    temperature: float      # 30-37°C typical
    agitation: float        # 100-1200 RPM
    
    # Calculated values
    biomass_od: float       # 0-200 OD600
    cer: float              # CO2 evolution rate (mmol/L/h)
    our: float              # O2 uptake rate (mmol/L/h)
    rq: float               # Respiratory quotient (CER/OUR)
    
    # Feed tracking
    feed_volume: float      # Liters
    substrate_conc: float   # g/L
    
    # Status
    phase: str              # lag, exponential, stationary, death
```

### Kinetic Models to Implement

1. **Monod kinetics** for growth:
   ```
   μ = μ_max * S / (K_s + S)
   ```

2. **DO cascade** response:
   ```
   DO_setpoint → agitation PID → DO response (with lag)
   ```

3. **pH drift** and correction:
   ```
   pH trend from metabolism + acid/base addition response
   ```

---

## Technology Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| Control Service | Python + asyncio | Fast dev, good OPC libs |
| OPC-UA Client | asyncua | Async, well-maintained |
| Time-series DB | TimescaleDB | PostgreSQL-compatible, fast |
| Message Queue | Redis Streams | Lightweight, fast |
| AI Advisor | OpenClaw skill | Reuse existing infra |
| Web UI | React + Tremor | Fast dashboards |
| Audit Log | Immutable append-only | Compliance |

---

## Files to Create

```
fermware-controller/
├── README.md
├── pyproject.toml
├── docker-compose.yml
├── src/
│   ├── fermware/
│   │   ├── __init__.py
│   │   ├── simulator/          # OPC synthetic data
│   │   │   ├── __init__.py
│   │   │   ├── kinetics.py     # Monod, etc.
│   │   │   ├── bioreactor.py   # State machine
│   │   │   └── opc_server.py   # Fake OPC-UA server
│   │   ├── control/            # Validated control loops
│   │   │   ├── __init__.py
│   │   │   ├── pid.py
│   │   │   ├── cascade.py
│   │   │   └── safety.py
│   │   ├── audit/              # 21 CFR Part 11
│   │   │   ├── __init__.py
│   │   │   ├── logger.py
│   │   │   └── signatures.py
│   │   ├── advisor/            # AI integration
│   │   │   ├── __init__.py
│   │   │   └── openclaw_skill.py
│   │   └── api/                # REST API
│   │       ├── __init__.py
│   │       └── routes.py
│   └── tests/
└── config/
    └── default.yaml
```

---

## Next Steps

1. **Create project skeleton** with pyproject.toml
2. **Build OPC synthetic data generator** (kinetics + bioreactor model)
3. **Create fake OPC-UA server** for testing
4. **Build basic control loops** (PID for pH, DO)
5. **Add audit logging** (simple append-only first)
6. **Create OpenClaw skill** for AI advisor integration
