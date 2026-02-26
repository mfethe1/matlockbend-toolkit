import json
import os
import datetime

path = "trading/schwab_token.json"
if os.path.exists(path):
    with open(path, "r") as f:
        data = json.load(f)
    
    if "token" in data and isinstance(data["token"], dict):
        print(f"Flattening token structure in {path}...")
        token_data = data["token"]
        
        # Convert numeric timestamp to ISO format for expires_at
        if "expires_at" in token_data:
            ts = token_data["expires_at"]
            if isinstance(ts, (int, float)):
                try:
                    dt = datetime.datetime.fromtimestamp(ts)
                    token_data["expires_at"] = dt.isoformat()
                except Exception as e:
                    print(f"Failed to convert expires_at: {e}")

        # Ensure refresh_token is top level
        # token_data already has it.
        
        with open(path, "w") as f:
            json.dump(token_data, f, indent=2)
        print("Done.")
    else:
        print("Structure already flat or unknown.")
else:
    print(f"File {path} not found.")
