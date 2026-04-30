import json
import subprocess
import sys

TRANSIENT_ERROR_PATTERNS = (
    "cron: job interrupted by gateway restart",
)


def is_transient_restart_interruption(state: dict) -> bool:
    last_error = (state.get('lastError') or '').strip().lower()
    return any(pattern in last_error for pattern in TRANSIENT_ERROR_PATTERNS)


def check_stale_crons():
    try:
        result = subprocess.run(['openclaw', 'cron', 'list', '--json'], capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)

        jobs = data.get('jobs', [])
        failing_jobs = []
        transient_jobs = []

        for job in jobs:
            if not job.get('enabled', False):
                continue

            state = job.get('state', {})
            errors = state.get('consecutiveErrors', 0)
            last_status = state.get('lastStatus')

            if last_status != 'error' or errors <= 0:
                continue

            record = {
                'name': job.get('name', 'Unknown'),
                'id': job.get('id', 'Unknown'),
                'errors': errors,
                'lastError': state.get('lastError', 'Unknown'),
                'lastErrorReason': state.get('lastErrorReason', 'Unknown')
            }

            if is_transient_restart_interruption(state):
                transient_jobs.append(record)
            else:
                failing_jobs.append(record)

        if transient_jobs:
            print("\033[1;33mIgnoring transient cron interruptions caused by gateway restart:\033[0m")
            for j in transient_jobs:
                print(f"  - {j['name']} (ID: {j['id']})")

        if failing_jobs:
            print("\033[0;31mFAILED CRON JOBS DETECTED:\033[0m")
            for j in failing_jobs:
                print(f"  - {j['name']} (ID: {j['id']})")
                print(f"    Errors: {j['errors']}, Reason: {j['lastErrorReason']}")
                print(f"    Last Error: {j['lastError']}")
            sys.exit(1)

        print("\033[0;32mAll enabled cron jobs are healthy or only have transient restart interruptions.\033[0m")
        sys.exit(0)

    except Exception as e:
        print(f"Error checking crons: {e}")
        sys.exit(2)


if __name__ == "__main__":
    check_stale_crons()
