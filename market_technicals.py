import requests
import csv
import io
import statistics

# Stooq tickers: ^SPX (S&P 500), BTC.V (Bitcoin)
SOURCES = {
    "SPX": "https://stooq.com/q/d/l/?s=^spx&i=d",
    "BTC": "https://stooq.com/q/d/l/?s=btc.v&i=d"
}

def calculate_rsi(prices, period=14):
    if len(prices) < period + 1:
        return 50.0
    
    # Prices are chronological (Old -> New)
    # Deltas: price[i] - price[i-1]
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    
    # We want the last 'period' deltas
    recent_deltas = deltas[-period:]
    
    gains = [d for d in recent_deltas if d > 0]
    losses = [-d for d in recent_deltas if d < 0]
    
    if len(gains) == 0: avg_gain = 0
    else: avg_gain = sum(gains) / period
        
    if len(losses) == 0: avg_loss = 0
    else: avg_loss = sum(losses) / period
    
    if avg_loss == 0:
        return 100.0
    
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))

def get_technicals(ticker="SPX"):
    url = SOURCES.get(ticker, SOURCES["SPX"])
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        
        # Parse CSV
        f = io.StringIO(r.text)
        reader = csv.DictReader(f)
        rows = list(reader)
        
        if not rows:
            return {"error": "No data rows"}
            
        # Stooq returns chronological (Oldest -> Newest)
        closes = []
        for row in rows:
            try:
                closes.append(float(row['Close']))
            except:
                pass
                
        if len(closes) < 200:
            return {"error": f"Insufficient history: {len(closes)}"}
            
        current_price = closes[-1]
        sma50 = statistics.mean(closes[-50:])
        sma200 = statistics.mean(closes[-200:])
        rsi = calculate_rsi(closes)
        
        # Scoring Logic (-1 to +1)
        score = 0.0
        
        # Trend (Weight 0.6)
        # Price > SMA200 = Bullish (+0.3)
        # Price > SMA50 = Bullish (+0.3)
        if current_price > sma200:
            score += 0.3
        else:
            score -= 0.3
            
        if current_price > sma50:
            score += 0.3
        else:
            score -= 0.3
                
        # Momentum (Weight 0.4) - RSI
        # > 55 Bullish, < 45 Bearish
        if rsi > 55:
            score += 0.4
        elif rsi < 45:
            score -= 0.4
            
        if rsi > 70:
            note = "Overbought"
        elif rsi < 30:
            note = "Oversold"
        else:
            note = "Neutral"

        return {
            "symbol": ticker,
            "price": current_price,
            "sma50": sma50,
            "sma200": sma200,
            "rsi": rsi,
            "score": round(score, 2),
            "note": note
        }

    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    print(get_technicals("SPX"))
    print(get_technicals("BTC"))
