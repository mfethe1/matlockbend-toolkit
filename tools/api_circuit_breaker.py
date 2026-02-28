#!/usr/bin/env python3
import os
import sys
import time
import subprocess
import signal
import json
from pathlib import Path

# Configuration
LOCK_FILE = Path("/tmp/api_cooldown.lock")
COOLDOWN_SECONDS = 300  # 5 minutes default
ERROR_STRINGS = [
    "rate limit reached",
    "429 Too Many Requests",
    "API key quota exceeded",
    "FailoverError: LLM request timed out",
    "Resource has been exhausted"
]

def check_circuit():
    """Returns True if circuit is CLOSED (ok to proceed), False if OPEN (blocked)."""
    if LOCK_FILE.exists():
        try:
            mtime = LOCK_FILE.stat().st_mtime
            age = time.time() - mtime
            if age < COOLDOWN_SECONDS:
                remaining = int(COOLDOWN_SECONDS - age)
                print(f"🛑 CIRCUIT OPEN: API cooldown active. {remaining}s remaining.", file=sys.stderr)
                return False
            else:
                # Expired lock
                print("🟢 CIRCUIT CLOSED: Cooldown expired. Removing lock.", file=sys.stderr)
                try:
                    LOCK_FILE.unlink()
                except FileNotFoundError:
                    pass
                return True
        except Exception as e:
            print(f"⚠️ Circuit check error: {e}", file=sys.stderr)
            # Fail open on check error to avoid permanent blockage
            return True
    return True

def trip_circuit(reason="Unknown"):
    """Trips the circuit breaker, blocking future calls."""
    try:
        with open(LOCK_FILE, "w") as f:
            f.write(f"{time.time()}|{reason}")
        print(f"💥 CIRCUIT TRIPPED: {reason}. Cooldown for {COOLDOWN_SECONDS}s.", file=sys.stderr)
    except Exception as e:
        print(f"⚠️ Failed to trip circuit: {e}", file=sys.stderr)

def run_command(cmd_args):
    """Runs the command and monitors for rate limit errors."""
    if not check_circuit():
        sys.exit(75)  # EX_TEMPFAIL

    try:
        # Run subprocess, capturing output to scan for errors
        # allow output to stream to stdout/stderr while capturing it?
        # streaming + capturing is hard without threads/asyncio.
        # For simplicity, let's capture it (buffered) and print it after completion or error.
        # This means long-running jobs won't show output until done.
        # Given these are cron jobs, that's usually acceptable.
        
        result = subprocess.run(
            cmd_args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        stdout_str = result.stdout
        stderr_str = result.stderr
        
        # Print output to original streams
        if stdout_str:
            print(stdout_str, end='')
        if stderr_str:
            print(stderr_str, end='', file=sys.stderr)

        full_output = (stdout_str or "") + (stderr_str or "")
        
        # Check for error patterns
        trip_reason = None
        for err_str in ERROR_STRINGS:
            if err_str in full_output:
                trip_reason = err_str
                break
        
        if trip_reason:
            trip_circuit(f"Detected error: {trip_reason}")
            # If we tripped, exit with failure even if command returned 0
            if result.returncode == 0:
                sys.exit(1)
        
        sys.exit(result.returncode)

    except Exception as e:
        print(f"❌ Execution failed: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print("Usage: api_circuit_breaker.py <command> [args...]", file=sys.stderr)
        print("       api_circuit_breaker.py --check (returns 0 if OK, 1 if blocked)", file=sys.stderr)
        print("       api_circuit_breaker.py --trip (manually trip circuit)", file=sys.stderr)
        sys.exit(1)

    cmd = sys.argv[1]
    
    if cmd == "--check":
        sys.exit(0 if check_circuit() else 1)
    elif cmd == "--trip":
        trip_circuit("Manual trigger")
        sys.exit(0)
    else:
        # Treat arguments as command
        # sys.argv[1:] includes the command and its args
        run_command(sys.argv[1:])

if __name__ == "__main__":
    main()
