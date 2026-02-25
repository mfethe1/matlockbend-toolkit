import json
import os
import sys
import requests
from schwab_client import SchwabClient

def main():
    # Initialize client (loads token from default path)
    client = SchwabClient()
    
    # Ensure we have a valid token
    try:
        if client.token_is_expired():
            print("Token expired, refreshing...")
            client.refresh_access_token()
        elif not client.load_token():
            print("No token found. Please run authentication flow first.")
            return
    except Exception as e:
        print(f"Auth error: {e}")
        return

    print("Fetching positions from Schwab API...")
    
    # Get access header
    headers = client.access_header()
    
    # Get account numbers (hash values)
    # Endpoint: GET /trader/v1/accounts/accountNumbers
    base_url = "https://api.schwabapi.com/trader/v1"
    
    try:
        resp = requests.get(f"{base_url}/accounts/accountNumbers", headers=headers)
        if resp.status_code != 200:
            print(f"Error fetching account numbers: {resp.status_code} {resp.text}")
            return
            
        accounts = resp.json()
        print(f"Found {len(accounts)} accounts.")
        
        target_cusip = "91337M104"
        found_any = False

        for acct in accounts:
            account_hash = acct.get("hashValue")
            if not account_hash:
                continue
                
            print(f"Checking account {account_hash}...")
            
            # Get positions for this account
            # Endpoint: GET /trader/v1/accounts/{accountNumber}?fields=positions
            pos_resp = requests.get(f"{base_url}/accounts/{account_hash}?fields=positions", headers=headers)
            
            if pos_resp.status_code != 200:
                print(f"Error fetching positions for {account_hash}: {pos_resp.status_code}")
                continue
                
            acct_data = pos_resp.json()
            # The structure is usually acct_data['securitiesAccount']['positions']
            
            securities_account = acct_data.get("securitiesAccount", {})
            positions = securities_account.get("positions", [])
            
            if not positions:
                print("  No positions.")
                continue
                
            print(f"  Found {len(positions)} positions.")
            
            for p in positions:
                instrument = p.get("instrument", {})
                cusip = instrument.get("cusip", "N/A")
                symbol = instrument.get("symbol", "N/A")
                quantity = p.get("longQuantity", 0) + p.get("shortQuantity", 0)
                asset_type = instrument.get("assetType", "Unknown")
                
                print(f"    - {symbol} ({cusip}): {quantity} ({asset_type})")
                
                # Check for match
                if cusip == target_cusip:
                    found_any = True
                    print("\n!!! FOUND TARGET CUSIP !!!")
                    print(f"  Symbol: {symbol}")
                    print(f"  Quantity: {quantity}")
                    print(f"  Asset Type: {asset_type}")
                    print(json.dumps(p, indent=2))
                
                # Also print others briefly for context
                # print(f"    - {symbol} ({cusip}): {quantity}")

        if not found_any:
            print(f"\nTarget CUSIP {target_cusip} NOT found in any account.")
            print("It might have been removed already, or the API visibility is restricted.")

    except Exception as e:
        print(f"API Request failed: {e}")

if __name__ == "__main__":
    main()
