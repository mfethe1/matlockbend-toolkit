from dataclasses import dataclass
from typing import Optional, Dict, Literal

@dataclass
class Snapshot:
    symbol: str
    technical_score: float   # -1.0 to +1.0 (Breakout/Trend)
    flow_score: float        # -1.0 to +1.0 (Options/Derivs)
    sentiment_score: float   # -1.0 to +1.0 (Social/News)
    macro_score: float       # -1.0 to +1.0 (Rates/Yields/Energy)
    cot_z_score: Optional[float] = None
    iv_rank: Optional[float] = None

class PlaybookRouter:
    """
    Selects the optimal trading strategy based on multi-factor regime.
    """
    
    @staticmethod
    def select_playbook(s: Snapshot) -> Dict:
        """
        Returns: { 'playbook': str, 'size_mult': float, 'reason': str }
        """
        
        # 1. Divergence Guard (The "Anti-Pattern")
        # If Price is breaking out (+Tech) but Flow & Sentiment are negative
        if s.technical_score > 0.6 and s.flow_score < -0.15 and s.sentiment_score < -0.15:
            return {
                "playbook": "DIVERGENCE_FADE",
                "size_mult": 0.0,  # Default to NO TRADE or very small fade
                "reason": f"Tech bullish (+{s.technical_score}) but Flow/Sent bearish ({s.flow_score}/{s.sentiment_score})"
            }

        # 2. Volatility Regime (Structure Selection)
        # High IV -> Credit strategies; Low IV -> Debit/Directional
        if s.iv_rank is not None:
            if s.iv_rank > 75:
                return {
                    "playbook": "VOL_REGIME_CREDIT",
                    "size_mult": 0.75,
                    "reason": f"IV Rank Extreme ({s.iv_rank}) -> Sell Premium / Defined Risk"
                }
            elif s.iv_rank < 25:
                # If also directional alignment, go for it
                agreement = (s.technical_score > 0) == (s.flow_score > 0)
                if agreement and abs(s.technical_score) > 0.5:
                    return {
                        "playbook": "VOL_REGIME_DEBIT",
                        "size_mult": 1.25,
                        "reason": f"IV Rank Low ({s.iv_rank}) + Directional Agreement -> Long Gamma/Vega"
                    }

        # 3. Positioning Reversal (COT-Led)
        # Slow money (COT) is at extremes -> look for mean reversion triggers
        if s.cot_z_score is not None:
            if s.cot_z_score <= -1.5: # Extreme Short Positioning (Bullish Fuel)
                if s.technical_score > 0.2 and s.flow_score > 0.1:
                    return {
                        "playbook": "POSITIONING_REVERSAL_LONG",
                        "size_mult": 1.5,
                        "reason": f"COT Extreme Short (z={s.cot_z_score}) + Fast Money Turning Up"
                    }
            elif s.cot_z_score >= 1.5: # Extreme Long Positioning (Bearish Fuel)
                if s.technical_score < -0.2 and s.flow_score < -0.1:
                    return {
                        "playbook": "POSITIONING_REVERSAL_SHORT",
                        "size_mult": 1.5,
                        "reason": f"COT Extreme Long (z={s.cot_z_score}) + Fast Money Turning Down"
                    }

        # 4. Macro Trend Follow (Default)
        # If no extremes, follow the dominant macro + tech trend
        # Macro acts as a risk throttle
        
        # Calculate composite alignment
        # Weights: Tech 30%, Flow 30%, Macro 20%, Sentiment 20%
        comp = (0.3*s.technical_score) + (0.3*s.flow_score) + (0.2*s.macro_score) + (0.2*s.sentiment_score)
        
        # Macro Throttle
        if s.macro_score < -0.3 and comp > 0:
            # Bullish signal fighting bearish macro -> Cut size
            return {
                "playbook": "MACRO_THROTTLED_LONG",
                "size_mult": 0.5,
                "reason": "Bullish signals fighting Bearish Macro -> Reduced Size"
            }
        
        if abs(comp) > 0.4:
            side = "LONG" if comp > 0 else "SHORT"
            return {
                "playbook": f"TREND_FOLLOW_{side}",
                "size_mult": 1.0,
                "reason": f"Standard Trend (Comp={comp:.2f})"
            }

        return {
            "playbook": "WAIT_NO_TRADE",
            "size_mult": 0.0,
            "reason": f"Low conviction (Comp={comp:.2f})"
        }

if __name__ == "__main__":
    # Test Cases
    scenarios = [
        Snapshot("BTC", 0.8, -0.2, -0.3, 0.1, 0.5, 50), # Divergence
        Snapshot("GLD", 0.3, 0.4, 0.1, -0.5, 0.0, 50),  # Macro Fight
        Snapshot("WHEAT", 0.4, 0.3, 0.2, 0.1, -1.8, 30), # COT Reversal
        Snapshot("SPY", 0.6, 0.6, 0.5, 0.4, 0.0, 15),   # Vol Regime (Low IV + Bullish)
    ]
    
    for snap in scenarios:
        res = PlaybookRouter.select_playbook(snap)
        print(f"[{snap.symbol}] -> {res['playbook']} (Size: {res['size_mult']}x) | {res['reason']}")
