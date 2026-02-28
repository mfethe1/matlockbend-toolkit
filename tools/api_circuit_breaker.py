import os
import time
import sys
import json

LOCK_FILE = "/tmp/api_cooldown.lock"
COOLDOWN_SECONDS = 300  # 5 minutes

def check_circuit():
    if os.path.exists(LOCK_FILE):
        try:
            mtime = os.path.getmtime(LOCK_FILE)
            age = time.time() - mtime
            if age < COOLDOWN_SECONDS:
                remaining = int(COOLDOWN_SECONDS - age)
                print(f"CIRCUIT_OPEN: API rate limit cooldown active. Try again in {remaining}s.")
                sys.exit(1)
            else:
                # Expired lock
                os.remove(LOCK_FILE)
                print("CIRCUIT_CLOSED: Cooldown expired. Proceed.")
                sys.exit(0)
        except Exception as e:
            # Fallback if file read fails
            print(f"CIRCUIT_ERROR: {e}")
            sys.exit(0)
    else:
        print("CIRCUIT_CLOSED: No cooldown active.")
        sys.exit(0)

def trip_circuit():
    try:
        with open(LOCK_FILE, "w") as f:
            f.write(str(time.time()))
        print(f"CIRCUIT_TRIPPED: API cooldown enabled for {COOLDOWN_SECONDS}s.")
    except Exception as e:
        print(f"CIRCUIT_ERROR: Failed to trip circuit: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "trip":
        trip_circuit()
    else:
        check_circuit()