# Massive.com API Fix - 2026-02-12

## Issue
Massive.com options snapshot endpoint returning 404 when using manually constructed option ticker.

## Root Cause
The `_build_option_ticker()` method in `massive_client.py` attempts to construct OCC-formatted tickers manually (e.g., `O:SPY20260219C00600000`). However, the actual contract ticker format from Massive.com's API is slightly different (e.g., `O:SPY260212C00500000`).

## Solution
Instead of manually constructing the option ticker, **fetch it from the options chain endpoint first**:

1. Call `get_options_chain()` with filters (strike, expiration, type)
2. Extract the `ticker` field from the matching contract
3. Use that ticker directly in the snapshot endpoint

## Test Results (08:22 EST)

### ✅ Working Endpoints
- Options chain: `v3/reference/options/contracts` → 200 OK
- Options snapshot: `v3/snapshot/options/SPY/{ticker}` → 200 OK (when using chain ticker)
- Previous day data: `v2/aggs/ticker/SPY/prev` → 200 OK

### ❌ Broken Approach
- Manual ticker construction → 404 Not Found

## Recommended Code Change

```python
def get_options_snapshot_by_filters(self, ticker: str, strike: float, 
                                    expiration: str, option_type: str) -> Optional[Dict]:
    """Get options snapshot by fetching contract from chain first."""
    
    # Step 1: Get matching contract from chain
    chain = self.get_options_chain(
        ticker=ticker,
        expiration_gte=expiration,
        expiration_lte=expiration
    )
    
    # Step 2: Filter by strike and type
    normalized_type = option_type.lower().strip()
    matching = [
        c for c in chain 
        if abs(c.get('strike_price', 0) - strike) < 0.01 
        and c.get('contract_type', '').lower() == normalized_type
    ]
    
    if not matching:
        print(f"No contract found for {ticker} {strike} {expiration} {option_type}")
        return None
    
    # Step 3: Get snapshot with actual ticker
    contract_ticker = matching[0]['ticker']
    url = f"{self.base_url}/v3/snapshot/options/{ticker}/{contract_ticker}"
    params = {"apiKey": self.api_key}
    
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    
    return response.json().get('results', {})
```

## Action Items

- [ ] Update `massive_client.py` with new method
- [ ] Deprecate `_build_option_ticker()` manual construction
- [ ] Test with Rosie's trading flow
- [ ] Update `main.py` to use new method

## Status
**Issue:** RESOLVED (workaround identified)
**Blocker Status:** REMOVED - Greeks data accessible via chain lookup
**Owner:** Macklemore (Backend)
**Priority:** Medium (can trade without Greeks, but nice to have)
