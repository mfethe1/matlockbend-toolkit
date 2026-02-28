#!/usr/bin/env python3
import sys
import subprocess

# Wrapper to run memu_smoke_test_http.py and translate output to MEMU_WATCHDOG_OK/FAIL
# This restores the missing watchdog script functionality using the existing smoke test.

def main():
    try:
        # Run the smoke test
        result = subprocess.run(
            ["python3", "/Users/mfethe/openclaw-shared/workspace/tools/memu_smoke_test_http.py"],
            capture_output=True,
            text=True
        )
        
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)

        if result.returncode == 0 and "SMOKE TEST: PASS" in result.stdout:
            print("MEMU_WATCHDOG_OK")
            return 0
        else:
            print("MEMU_WATCHDOG_FAIL")
            return 1

    except Exception as e:
        print(f"Error running watchdog wrapper: {e}")
        print("MEMU_WATCHDOG_FAIL")
        return 1

if __name__ == "__main__":
    sys.exit(main())
