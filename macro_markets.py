
import requests
import json
from datetime import datetime

def fetch_polymarket_events():
    """Fetch active Polymarket events related to macro/Fed/recession."""
    # Attempting to fetch active markets. Note: API default sort is often oldest first.
    # We fetch a larger limit to increase chances of finding recent ones.
    url = "https://clob.polymarket.com/markets?active=true&closed=false&limit=500"
    
    try:
        r = requests.get(url)
        data = r.json()
        
        relevant_markets = []
        keywords = ["Fed", "Rate", "Recession", "Inflation", "CPI", "GDP", "2026", "Election"]
        
        if "data" in data and isinstance(data["data"], list):
            print(f"DEBUG: Scanned {len(data['data'])} markets from API.")
            
            for m in data["data"]:
                # Strict active check
                if m.get("active") and not m.get("closed"):
                    question = m.get("question", "")
                    slug = m.get("market_slug", "")
                    end_date = m.get("end_date_iso", "")
                    
                    # Check if relevant keywords exist
                    is_relevant = any(k.lower() in question.lower() or k.lower() in slug.lower() for k in keywords)
                    
                    # Also check date relevance (ensure it's not old 2023 stuff lingering)
                    is_future = "2026" in end_date or "2027" in end_date
                    
                    if is_relevant and is_future:
                        relevant_markets.append({
                            "question": question,
                            "slug": slug,
                            "end_date": end_date,
                            "outcomes": m.get("outcomes"),
                            "description": m.get("description", "")[:100] + "..."
                        })
        
        # Sort by end date (soonest first)
        relevant_markets.sort(key=lambda x: x.get("end_date", "9999"))
        return relevant_markets[:15]
        
    except Exception as e:
        return [{"error": str(e)}]

if __name__ == "__main__":
    print("--- Polymarket Macro events (2026+) ---")
    poly = fetch_polymarket_events()
    print(json.dumps(poly, indent=2))
