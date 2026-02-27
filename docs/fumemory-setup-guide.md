# fumemory Setup Guide (Open Source + Secure)

## 1) Clone and initialize
```bash
git clone https://github.com/mfethe1/fumemory.git
cd fumemory
cp .env.example .env.local   # local-only, never commit
```

## 2) Requirements
- Python 3.11+
- PostgreSQL + pgvector (or hosted managed equivalent)
- Node.js only if you use the JS/TS tooling

## 3) Configure secrets (never commit)
- `MEMU_API_KEY`
- Database DSN (`DATABASE_URL`)
- `OPENAI_API_KEY` (if using embedding fallback)

All secrets must be loaded from environment/secret manager only.

## 4) Start local services
```bash
# Example if Docker compose is provided
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -e .
# then run API + migration path as documented by project scripts
```

## 5) Run smoke checks
```bash
MEMU_API_KEY=$MEMU_API_KEY ./scripts/memu_smoketest.sh
```

Checks include:
- health endpoint
- search endpoint contract behavior (`query_embedding` length and validation)
- backward-compatible alias validation (`/store/search`)
- write/read path smoke where enabled

## 6) Add community-friendly review gates
- PRs should include endpoint request/response examples and failure-case tests.
- Any change to route contracts requires migration notes and compatibility mode.
- Include rollback plan and expected blast radius.

## 7) Security defaults
- Never commit credentials
- Keep gateway/public keys in env-only files
- Add request-rate limits and strict validation on memory endpoints

## 8) Community contribution loop
- Open issue -> branch -> PR -> security review -> merge
- Prefer small reversible PRs with explicit tests
- Keep docs and code aligned in the same PR

## 9) Ongoing memory quality
- Use route/benchmark docs in `docs/memory-system.md`
- Add recurring evidence notes to `memory/YYYY-MM-DD.md` (or repo equivalent)

