import asyncio
import json
import os
import time
import uuid

import nats

NATS_URL = os.environ.get("NATS_URL", "nats://maglev.proxy.rlwy.net:55041")
SUBJECT = os.environ.get("NATS_SUBJECT", "swarm.tasks.test.claim")

async def main():
    token = str(uuid.uuid4())
    got = {"ok": False}
    
    print(f"Connecting to {NATS_URL}...")
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        nc = await nats.connect(NATS_URL, connect_timeout=5, tls=ctx)
    except Exception as e:
        print(f"TLS failed, trying plaintext: {e}")
        nc = await nats.connect(NATS_URL, connect_timeout=5)
    print("Connected.")
    
    # We'll just do standard pub/sub for the smoke test
    # (JetStream requires stream setup, standard pub/sub is fine for testing connectivity)

    async def handler(msg):
        data = msg.data.decode()
        print("RECV:", data)
        if token in data:
            got["ok"] = True

    sub = await nc.subscribe(SUBJECT, cb=handler)
    
    payload = {
        "task_id": f"smoke-{int(time.time())}",
        "lane": "test",
        "owner": "macklemore",
        "state": "claimed",
        "fencing_token": token,
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    
    print(f"Publishing to {SUBJECT}...")
    await nc.publish(SUBJECT, json.dumps(payload).encode())
    await nc.flush()
    
    # wait up to 3s for callback
    for _ in range(30):
        if got["ok"]:
            break
        await asyncio.sleep(0.1)
        
    await sub.unsubscribe()
    await nc.close()
    
    if not got["ok"]:
        raise SystemExit("FAIL: publish worked but subscribe did not receive token")
    print("PASS: NATS pub/sub roundtrip OK")

if __name__ == "__main__":
    asyncio.run(main())