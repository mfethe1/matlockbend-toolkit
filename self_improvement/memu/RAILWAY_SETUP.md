# memU on Railway (pgvector) — Setup Notes

## Current DB Service
- Railway service: `memu-pgvector16`
- Image: `pgvector/pgvector:pg16`
- pgvector extension: enabled (`vector`)
- Schema: `tasks`, `trajectories`, `memory_vectors`
- Volume: attached at `/var/lib/postgresql/data`

## How to fetch connection parameters (authorized operator)
```bash
railway service link memu-pgvector16
railway variable list -s memu-pgvector16 -k
```

Construct:
```
postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@$RAILWAY_PRIVATE_DOMAIN:5432/$POSTGRES_DB
```

## Security
Do not paste the connection string into public chat logs.
Store in 1Password or a local secret file (not committed).

## Next
Wire the agents to use a single env var (e.g., `MEMU_DATABASE_URL`).
