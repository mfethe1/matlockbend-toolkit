import json
import subprocess

def fix_crons():
    print("Fetching cron list...")
    out = subprocess.check_output(["openclaw", "cron", "list", "--json"], text=True)
    crons = json.loads(out)["jobs"]
    
    fixed = 0
    for cron in crons:
        delivery = cron.get("delivery", {})
        if delivery.get("channel") == "telegram" and delivery.get("to") == "-1005176175603":
            cron_id = cron["id"]
            name = cron.get('name')
            print(f"Fixing delivery for cron {cron_id} ({name})")
            subprocess.run(["openclaw", "cron", "edit", cron_id, "--no-deliver"], check=True)
            fixed += 1
            
    print(f"Fixed {fixed} cron jobs by disabling delivery to missing chat.")

if __name__ == "__main__":
    fix_crons()
