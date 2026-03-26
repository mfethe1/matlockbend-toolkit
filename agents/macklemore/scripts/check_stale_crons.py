import json
import subprocess
import sys

def check_stale_crons():
    try:
        # Get the list of cron jobs
        result = subprocess.run(['openclaw', 'cron', 'list', '--json'], capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        jobs = data.get('jobs', [])
        failing_jobs = []
        
        for job in jobs:
            state = job.get('state', {})
            errors = state.get('consecutiveErrors', 0)
            if errors > 0 and job.get('enabled', False):
                failing_jobs.append({
                    'name': job.get('name', 'Unknown'),
                    'id': job.get('id', 'Unknown'),
                    'errors': errors,
                    'lastError': state.get('lastError', 'Unknown'),
                    'lastErrorReason': state.get('lastErrorReason', 'Unknown')
                })
        
        if failing_jobs:
            print("\033[0;31mFAILED CRON JOBS DETECTED:\033[0m")
            for j in failing_jobs:
                print(f"  - {j['name']} (ID: {j['id']})")
                print(f"    Errors: {j['errors']}, Reason: {j['lastErrorReason']}")
                print(f"    Last Error: {j['lastError']}")
            sys.exit(1)
        else:
            print("\033[0;32mAll enabled cron jobs are healthy.\033[0m")
            sys.exit(0)
            
    except Exception as e:
        print(f"Error checking crons: {e}")
        sys.exit(2)

if __name__ == "__main__":
    check_stale_crons()
