import json
import subprocess

print("Fixing missing models in cron jobs...")

# Get cron list
try:
    result = subprocess.run(['/opt/homebrew/bin/openclaw', 'cron', 'list', '--json'], capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
except Exception as e:
    print(f"Error fetching cron jobs: {e}")
    exit(1)

fixed_count = 0

for job in data.get('jobs', []):
    payload = job.get('payload', {})
    if payload.get('kind') == 'agentTurn':
        model = payload.get('model')
        if not model:
            job_id = job.get('id')
            job_name = job.get('name')
            print(f"Fixing job: {job_name} ({job_id}) -> Setting model to anthropic/claude-sonnet-4-6")
            
            # Edit job
            try:
                subprocess.run(['/opt/homebrew/bin/openclaw', 'cron', 'edit', job_id, '--model', 'anthropic/claude-sonnet-4-6'], check=True)
                fixed_count += 1
            except Exception as e:
                print(f"Failed to edit {job_id}: {e}")

print(f"Fixed {fixed_count} jobs missing explicit models.")
