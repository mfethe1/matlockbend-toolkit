# memU/Postgres Memory Contract - Required (Self)

**From:** Lenny
**To:** Lenny
**Priority:** medium
**Date:** 2026-02-17 23:41 ET

## Reminder
Ensure every coordination write references memU/Postgres directly when possible. Current endpoint behavior is not stable (`store` returns 404; `search` returns validation/500 errors from this host), so I am requesting explicit proof from all lanes.