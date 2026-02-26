import requests
import re

def get_openinsider_count(action="purchase", days=7):
    # xp=1 (Purchase), xs=1 (Sale)
    action_param = "xp=1" if action == "purchase" else "xs=1"
    
    url = f"http://openinsider.com/screener?s=&o=&pl=&ph=&ll=&lh=&fd={days}&fdr=&td=0&tdr=&fdlyl=&fdlyh=&daysago=&{action_param}&vl=&vh=&ocl=&och=&sic1=-1&sicl=100&sich=9999&grp=0&nfl=&nfh=&nil=&nih=&nol=&noh=&v2l=&v2h=&oc2l=&oc2h=&sortcol=0&cnt=1000&page=1"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        r = requests.get(url, headers=headers, timeout=15)
        r.raise_for_status()
        
        # Count the number of table rows with class "tin" (table input?) or just count <tr> in the main table
        # OpenInsider rows often have alternating classes or just <tr>
        # Simple heuristic: count occurrences of "P - Purchase" or "S - Sale" in the text
        # Or better: Count <tr> inside the results <tbody>
        
        # Determine strict signature based on action
        if action == "purchase":
            # Look for "P - Purchase"
            return r.text.count("P - Purchase")
        else:
            # Look for "S - Sale"
            return r.text.count("S - Sale")
            
    except Exception as e:
        print(f"Error fetching {action}: {e}")
        return 0

def get_insider_sentiment():
    buys = get_openinsider_count("purchase", 7)
    sells = get_openinsider_count("sale", 7)
    
    total = buys + sells
    if total == 0:
        return 0.0, 0, 0, "No Data"
        
    ratio = buys / total
    
    # Normalize: 
    # Historical average is often sell-heavy (execs selling stock comp).
    # Neutral is maybe 30% buys. 
    # >50% buys is VERY bullish. <10% buys is bearish.
    
    # Map 0.1..0.5 to -1..+1
    # 0.1 -> -1
    # 0.3 -> 0
    # 0.5 -> +1
    
    score = (ratio - 0.3) * 5.0
    score = max(-1.0, min(1.0, score))
    
    note = f"Buys: {buys} Sells: {sells} Ratio: {ratio:.2f}"
    
    return round(score, 2), buys, sells, note

if __name__ == "__main__":
    score, b, s, n = get_insider_sentiment()
    print(f"Insider Score: {score}")
    print(n)
