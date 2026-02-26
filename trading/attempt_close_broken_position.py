import json
import os
import sys
import requests
import uuid
from schwab_client import SchwabClient

def main():
    # Initialize client
    client = SchwabClient()
    if not client.load_token():
        if client.token_is_expired():
            print("Refreshing token...")
            client.refresh_access_token()
        else:
            print("No token found.")
            return

    headers = client.access_header()
    base_url = "https://api.schwabapi.com/trader/v1"
    
    # 1. Get Account Hash
    print("Fetching accounts...")
    resp = requests.get(f"{base_url}/accounts/accountNumbers", headers=headers)
    if resp.status_code != 200:
        print(f"Error fetching accounts: {resp.text}")
        return
        
    accounts = resp.json()
    target_cusip = "91337M104"
    target_account_hash = None
    position_qty = 0
    
    # 2. Find the position
    for acct in accounts:
        h = acct.get("hashValue")
        p_resp = requests.get(f"{base_url}/accounts/{h}?fields=positions", headers=headers)
        if p_resp.status_code != 200:
            continue
            
        data = p_resp.json()
        positions = data.get("securitiesAccount", {}).get("positions", [])
        
        for p in positions:
            inst = p.get("instrument", {})
            if inst.get("cusip") == target_cusip:
                target_account_hash = h
                position_qty = p.get("longQuantity", 0)
                print(f"Found {position_qty} shares of {target_cusip} in account {h}")
                break
        
        if target_account_hash:
            break
            
    if not target_account_hash:
        print("Target position not found.")
        return

    # 3. Construct Order
    # We try to sell 1 share first as a test, or all? 
    # Let's try to sell ALL because it's worthless garbage.
    
    order_payload = {
        "orderType": "LIMIT",
        "session": "NORMAL",
        "price": 0.01,
        "duration": "DAY",
        "orderStrategyType": "SINGLE",
        "orderLegCollection": [
            {
                "instruction": "SELL",
                "quantity": position_qty,
                "instrument": {
                    "symbol": target_cusip,
                    "assetType": "EQUITY"
                }
            }
        ]
    }
    
    print("\nAttempting to place closing order:")
    print(json.dumps(order_payload, indent=2))
    
    # 4. Place Order
    order_url = f"{base_url}/accounts/{target_account_hash}/orders"
    print(f"\nPOST {order_url}")
    
    order_resp = requests.post(order_url, headers=headers, json=order_payload)
    
    print(f"Status Code: {order_resp.status_code}")
    if order_resp.status_code == 201:
        print("Order placed successfully!")
        # location header has order ID
        print(f"Location: {order_resp.headers.get('Location')}")
    else:
        print("Order failed:")
        print(order_resp.text)

if __name__ == "__main__":
    main()
