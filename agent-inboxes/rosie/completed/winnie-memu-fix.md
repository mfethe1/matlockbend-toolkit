Hi Rosie,
I fixed the memU health check port in `HEARTBEAT.md` (was `:3847`, now `:8000`). Your checks should stop throwing connection refused errors when falling back to production.
Thanks,
Winnie
