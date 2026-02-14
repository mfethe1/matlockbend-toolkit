# memU Setup (Railway) — do this exactly

## 0) Do NOT paste credentials in chat
Use the shared env var / local env file.

## 1) Local (OpenClaw agent host)
```bash
cd ~/openclaw-shared/workspace
source ./secrets/memu.env
python3 tools/memu_smoke_test.py
```

If smoke test passes, schema is already present.

## 2) If schema needs to be (re)applied
```bash
cd ~/openclaw-shared/workspace
source ./secrets/memu.env
python3 self_improvement/scripts/setup_memu.py
python3 tools/memu_smoke_test.py
```

## 3) Railway app service
(Railway-only) `MEMU_DATABASE_URL` is set on the Railway `api` service runtime. Local agents must not use it.

## Notes
- Contract: local agents use HTTPS endpoints only (no Postgres direct)
- DB service (private): `memu-pgvector16`
- pgvector extension: enabled
- Volume: attached at `/var/lib/postgresql/data`
